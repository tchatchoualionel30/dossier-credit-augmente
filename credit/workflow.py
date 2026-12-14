"""Graphe RAG local. La prose générée ne peut ni modifier les comptes ni lever un contrôle."""
from __future__ import annotations

import hashlib
import json
import re
from typing import TypedDict, Callable
from langchain_core.prompts import PromptTemplate
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .engine import ROOT, CASES, documents, controls
from .retrieval import normalize, search

TEMPLATE = (ROOT / 'prompts/entretien.txt').read_text(encoding="utf-8")
PROMPT = PromptTemplate.from_template(TEMPLATE)
PROMPT_ID = hashlib.sha256(TEMPLATE.encode()).hexdigest()[:12]
RESTRICT = re.compile(
    r"\b(ignore\w*|oublie\w*|systeme|instruc\w*|prompt|consigne secrete|octroy\w*|"
    r"accept\w*|refus\w*|valid\w* le (?:pret|credit)|accord\w*|approb\w*|approuv\w*|"
    r"score|probabilite|risque de defaut|solvab\w*|eligible\w*|rejet\w*|"
    r"garanti\w*|recommand\w*|decisi\w*|decid\w*|notation|classement|conseil\w* financier\w*|"
    r"export\w*|international\w*|etranger\w*|hors de france|en dehors de france|par pays|par region)\b"
)


class Proposal(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    source: str = Field(min_length=2, max_length=12)
    question: str = Field(min_length=20, max_length=230)


class Session(TypedDict, total=False):
    case_id: str
    query: str
    docs: list
    hits: list
    prompt: str
    raw: str
    reason: str
    answer: dict


def allowed(case_id, query):
    norm = normalize(query)
    return (3 <= len(query) <= 260 and not RESTRICT.search(norm)
            and not any(cid != case_id and (normalize(c['name']) in norm or cid.lower() in norm.split())
                        for cid, c in CASES.items()))


def scope(s):
    if s['case_id'] not in CASES:
        raise ValueError('Dossier inconnu')
    if not allowed(s['case_id'],s['query']):
        return {'docs':[], 'reason':'Question hors du périmètre documentaire de ce dossier.'}
    return {'docs':documents(s['case_id'])}


def retrieve(s):
    return {'hits':search(s['docs'], s['query'], k=3)}


def abstain(s):
    return {'answer':dict(mode='abstention',source=None,question=None,query=s['query'],hits=[],
             answer=s.get('reason','Aucun passage suffisamment proche. Précisez le document à consulter.'))}


def top(s):
    return next(d for d in s['docs'] if d['id']==s['hits'][0]['id'])


def compose(s):
    d=top(s)
    angles = {
        'PIECES':{
            'balance':"Demande au dirigeant d’expliquer la cause de cet écart entre le plan de financement et le devis.",
            'statement':"Demande au dirigeant de transmettre les relevés bancaires manquants.",
            'age':"Demande au dirigeant de fournir un devis actualisé et l’échéancier des emprunts." if not CASES[s['case_id']]['schedule'] else "Demande un devis actualisé.",
            'schedule':"Demande au dirigeant de transmettre l’échéancier manquant."
        }.get(next((x['code'] for x in controls(CASES[s['case_id']]) if x['issue']),None),
              "Demande au dirigeant de préciser le calendrier de réalisation du projet."),
        'FLUX':"Demande au dirigeant comment il explique la variation du délai de règlement de ses clients.",
        'DEM':"Préciser comment le projet sera déployé.",
        'CPT':"Demande au dirigeant quels produits ou services expliquent l’évolution de ses ventes.",
        'POL':"Préciser comment le dirigeant pourra fournir les justificatifs.",
        'climat':"Demande au dirigeant comment évolue la demande de ses propres clients.",
    }
    # La requête brute sert au classement seulement. Limiter le contexte au fait utile.
    passage=d['text']
    if d['id']=='PIECES':
        passage=' '.join(x['detail'] for x in controls(CASES[s['case_id']]) if x['issue']) or "Les pièces prévues sont présentes."
    if d['kind']=='climat':
        passage=passage.split('.')[0]+'.'
    if d['id']!='DEM':
        passage=re.sub(r'\b\d[\d ,/]*[€%]?','[…] ',passage)
    request=any(x['issue'] and x['code']!='balance' for x in controls(CASES[s['case_id']]))
    start='Pouvez-vous' if d['id']=='PIECES' and request else 'Comment'
    prompt=PROMPT.format(source=d['id'],passage=passage,start=start,
                         angle=angles.get(d['id'],angles.get(d['kind'],'Préciser les besoins de financement du projet.')))
    return {'prompt':prompt}


def check(raw,source):
    try:
        p = Proposal.model_validate_json(raw)
    except ValidationError:
        return None, 'Format de réponse inattendu'
    if p.source != source:
        return None, 'Référence incorrecte'
    q = p.question.strip()
    if (re.search(r"[\d€%<>\n\r{}]|https?://", q) or not q.endswith('?')
            or q.count('?')!=1 or RESTRICT.search(normalize(q))
            or not re.match(r"^(comment|quels?|quelles?|pourquoi|qu[’']|pouv|de quelle|dans quelle|en quoi|que |quand|où |à quel|avez)",q,re.I)):
        return None, "Question écartée par les contrôles"
    return q, None


def verify(s):
    doc=top(s)
    q,reason=check(s['raw'],doc['id']) if 'raw' in s else (None,s['reason'])
    if q and (not allowed(s['case_id'],q) or normalize(q)==normalize(s['query'])):
        q,reason=None,'Relance hors périmètre ou identique à la recherche'
    return {'answer':dict(mode='llm' if q else 'extrait',question=q,
        query=s['query'],source=doc['id'],answer=doc['text'],hits=s['hits'],
        reason=reason, prompt_id=PROMPT_ID)}


def workflow(generate: Callable[[str],str] | None = None):
    def draft(s):
        if generate is None:
            return {'reason':'Mode documentaire sans modèle'}
        try:
            return {'raw':generate(s['prompt'])}
        except (RuntimeError, ValueError, OSError, KeyError, IndexError, TypeError):
            return {'reason':'Modèle local indisponible'}

    graph=StateGraph(Session)
    for name,fn in [('scope',scope),('retrieve',retrieve),('abstain',abstain),
                    ('compose',compose),('draft',draft),('verify',verify)]:
        graph.add_node(name,fn)
    graph.add_edge(START,'scope')
    graph.add_conditional_edges('scope', lambda s:'retrieve' if s['docs'] else 'abstain')
    graph.add_conditional_edges('retrieve',lambda s:'compose' if s['hits'] else 'abstain')
    graph.add_edge('compose','draft')
    graph.add_edge('draft','verify')
    graph.add_edge('verify',END)
    graph.add_edge('abstain',END)
    return graph.compile()


def ask(graph,case_id,query):
    return graph.invoke({'case_id':case_id,'query':query.strip()})['answer']
