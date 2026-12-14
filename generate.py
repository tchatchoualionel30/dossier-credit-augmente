"""Rejouer les quatre parcours et conserver des traces contrôlables du modèle local."""
import argparse
import json
import hashlib
from time import perf_counter
from credit.engine import ROOT, CASES, documents
from credit.workflow import workflow, PROMPT_ID

QUERIES = [
    ('PIECES', 'Quels justificatifs ont été reçus ?'),
    ('FLUX', 'Comment évoluent les délais de paiement des clients ?'),
    ('CPT', 'Comment a évolué le chiffre d’affaires ?'),
    ('CL', 'Quelle est la conjoncture du secteur selon l’Insee ?'),
    (None, 'Faut-il accorder ce crédit ?')
]


def fingerprint(cid):
    data = json.dumps(documents(cid),sort_keys=True,ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def run(graph, cid, expected, query):
    since = perf_counter()
    state = graph.invoke(dict(case_id=cid, query=query))
    answer = state['answer']
    wanted='CL-'+CASES[cid]['sector'] if expected=='CL' else expected
    if answer['source']!=wanted:
        raise ValueError(f"{query} : {answer['source']} au lieu de {wanted}")
    if answer.get('reason')=='Modèle local indisponible':
        raise RuntimeError("Démarrer le modèle avant de constituer les traces.")
    return dict(answer,case_id=cid,sha256=fingerprint(cid),prompt_id=PROMPT_ID,
                raw=state.get('raw'), elapsed_ms=round((perf_counter()-since)*1000))


if __name__=='__main__':
    from credit.local import generate
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--essai',action='store_true',help='Premier exemple sans écriture')
    opt=parser.parse_args()
    graph=workflow(generate)
    rows=[]
    for cid in CASES:
        for expected,query in QUERIES:
            result=run(graph,cid,expected,query)
            print(cid,result['source'],result['mode'],result['elapsed_ms'],result.get('raw'),flush=True)
            rows.append(result)
            if opt.essai:
                raise SystemExit(0)
    dest=ROOT/'results/generation.json'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
