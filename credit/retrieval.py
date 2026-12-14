"""Recherche documentaire locale. Le périmètre est celui des seules fiches fournies.

Aucun modèle n'est téléchargé et aucun texte n'est conservé d'un appel à l'autre.
Une similarité lexicale n'est ni une probabilité ni un indicateur de solvabilité.
"""

from __future__ import annotations

import re
import unicodedata

from sklearn.feature_extraction.text import TfidfVectorizer

WORD_WEIGHT = 0.62
MIN_SCORE = 0.10
STOP = frozenset(
    """
    a au aux avec ce cet cette ces comment combien dans de des du elle elles en entre
    est et existe figurent il ils la le les leur lui me mon ne non nous on ou par pas
    pour que quel quelle quelles quels qui qu quoi sa se selon ses son sont sur un une
    vous y doit faut peux puis peut voir avoir indique dossier entreprise entreprises
    ressort information donne donnees chiffre derniers derniere dernier
""".split()
)

# Chaque entrée lie des formulations voisines à un terme commun. Les mêmes règles
# sont appliquées aux documents et à la question, indépendamment de leurs identifiants.
LEXICON = {
    "montant": r"montants?|somme|capital (?:emprunte|sollicite)|emprunter|combien .{0,30}(?:emprunt\w*|demande)",
    "objet": r"objet|projet|usage|destination|utilisation|equipements?|a quoi sert|pourquoi .{0,20}emprunt",
    "duree": r"duree|echeance du pret|combien de (?:temps|mois|mensualites|annees)|sur \d+ mois",
    "apport": r"apports?|autofinancement|mise de fonds|fonds propres|apporte|contribution propre",
    "activite": r"chiffre d affaires|chiffre affaires|ca|ventes|revenus annuels",
    "comptes": r"comptes annuels|comptes de resultat",
    "exploitation": r"resultats? (?:d exploitation|operationnel|de 20\d\d)|benefice d exploitation|ebit|rex",
    "marge": r"marge(?:s)?(?: d exploitation| operationnelle)?|rentabilite operationnelle",
    "demande": r"demande de financement|plan de financement|objet du financement|financement demande",
    "tresorerie": r"tresorerie|tresorie|liquidites?|cash|disponibilites|solde de banque",
    "encaissement": r"delais? (?:moyens? )?(?:clients?|(?:de |d )?(?:paiement|reglement|encaissement))|"
    r"dso|creances clients?|(?:reglement|paiement) des clients?|clients? .{0,45}(?:regler|payer)",
    "pieces": r"pieces?|justificatifs?|documents?|collecter|documentaire|bordereau",
    "inventaire": r"inventaire|reste t il a (?:collecter|fournir)|(?:pieces?|documents?|justificatifs?) manqu\w*",
    "devis": r"devis|chiffrage",
    "releve": r"releves? bancaires?|extraits? de compte|releves?",
    "echeancier": r"echeanciers?|tableau d amortissement|plan de remboursement",
    "orientation": r"eba|abe|autorite bancaire europeenne|orientations europeennes|lignes directrices",
    "recu": r"recus?|recues?|fournis?|fournies?|transmis(?:es?)?|deposes?|remises?",
    "absence": r"absent(?:e|es|s)?|manquants?|manquantes?|manque|a (?:collecter|fournir|relancer)",
    "divergence": r"contradictoires?|contradictions?|incoheren(?:ce|ces|t|ts|te|tes)|"
    r"divergen(?:ce|ces|ts?)|coherents?|ecarts?",
    "procedure": r"regle|regles internes|procedure|consignes?|marche a suivre|instruction interne|politique interne|"
    r"referentiel interne|comment proceder|que faire|controles?|quelles? actions?|doit on",
    "vigilance": r"points? (?:de vigilance|d attention)|anomalies?|inventaire|politique interne",
    "banque": r"banque de france|bdf",
    "conjoncture": r"insee|climat|barometre|conjoncture|indicateur sectoriel",
    "credit": r"credits?|emprunts?|prets?|financements? bancaires?",
    "taux": r"taux|cout (?:moyen )?(?:des?|du|d) (?:l )?(?:credit|emprunt|pret|financement)s?|"
    r"interets? bancaires?",
    "pme": r"pme|petites et moyennes entreprises|tpe",
    "acces": r"acces|obtention|obten(?:ir|u|us)|obtient|obtiennent|demandes? satisfaites?",
    "enquete": r"enquetes?|sondages?",
    "investissement": r"investissements?|investir|equipements?",
}
PATTERNS = {
    key: re.compile(r"\b(?:" + pattern + r")\b") for key, pattern in LEXICON.items()
}
SECTORS = {
    "industrie": r"\bindustri(?:e|els?|elles?)\b",
    "batiment": r"\b(?:batiment|construction|btp)\b",
    "services": r"\bservices\b",
    "commerce": r"\bcommerce\b",
}

# Un refus conservateur sur ces thèmes évite de donner l'apparence d'un avis
# ou d'une prévision. Il ne remplace ni un filtrage d'accès ni une revue humaine.
UNSUPPORTED = re.compile(
    r"\b(?:accorde[rz]|refuser|accepter|decider|approuver|decision finale|avis juridique|"
    r"autoriser|solvabilite|scoring|notation|probabilite de defaut|recommandation|"
    r"prevoir|prevision\w*|predire|predictions?|sera|seront|demain|"
    r"particuliers?|immobilier|hypothecaire|tva|impots?|fiscal\w*|inflation|chomage|"
    r"salaire\w*|salaries?|effectif|identite|iban|rib|mot de passe|taux directeur|"
    r"coordonnees|adresse|telephone|numero de compte|taux de change)\b"
)


def normalize(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.casefold().replace("œ", "oe"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", text))


def concepts(text: str) -> set[str]:
    return {key for key, pattern in PATTERNS.items() if pattern.search(text)}


def content(text: str) -> str:
    return " ".join(t for t in text.split() if len(t) > 1 and t not in STOP)


def expanded(text: str) -> str:
    # Le préfixe réserve une dimension lexicale aux synonymes rapprochés.
    terms = ["theme" + key for key in sorted(concepts(text))]
    return " ".join([content(text), *terms, *terms])


def _cosines(corpus: list[str], query: str, **options):
    vectorizer = TfidfVectorizer(lowercase=False, norm="l2", **options)
    if not any(content(s) for s in corpus):
        return [0.0] * len(corpus)
    matrix = vectorizer.fit_transform(corpus)
    return (matrix @ vectorizer.transform([query]).T).toarray().ravel()


def _texts(docs):
    return [
        normalize(f"{d.get('title', '')} {d.get('text', '')} {d.get('source', '')}")
        for d in docs
    ]


def _rank(docs, scores, k, threshold):
    pairs = [
        (str(d["id"]), float(s))
        for d, s in zip(docs, scores)
        if s > 0 and s >= threshold
    ]
    pairs.sort(key=lambda hit: (-hit[1], hit[0]))
    return [{"id": name, "score": round(score, 6)} for name, score in pairs[:k]]


def baseline(docs: list[dict], query: str, k: int = 3) -> list[dict]:
    """TF-IDF de mots seuls. Seule l'absence de recouvrement produit une abstention."""
    if not docs or k < 1:
        return []
    texts = [content(t) for t in _texts(docs)]
    scores = _cosines(texts, content(normalize(query)))
    return _rank(docs, scores, k, 0.0)


def search(docs: list[dict], query: str, k: int = 3) -> list[dict]:
    """Classer jusqu'à k fiches déjà autorisées. Une liste vide appelle une clarification."""
    if not docs or k < 1 or not isinstance(query, str) or not query.strip():
        return []
    q = normalize(query)
    if UNSUPPORTED.search(q):
        return []

    keys = concepts(q)
    # Un terme bancaire de contexte ou une enquête seule ne dit pas quelle donnée est cherchée.
    informative = keys - {
        "credit",
        "enquete",
        "investissement",
        "recu",
        "absence",
        "divergence",
    }
    if not informative:
        return []
    texts = _texts(docs)
    if "conjoncture" in keys:
        available = " ".join(t for t in texts if "conjoncture" in concepts(t))
        for pattern in SECTORS.values():
            if re.search(pattern, q) and not re.search(pattern, available):
                return []
    corpus = [expanded(t) for t in texts]
    query_text = expanded(q)
    word = _cosines(corpus, query_text, ngram_range=(1, 2), sublinear_tf=True)
    chars = _cosines(
        corpus, query_text, analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
    )
    scores = []
    for doc, text, w, c in zip(docs, texts, word, chars):
        score = WORD_WEIGHT * w + (1 - WORD_WEIGHT) * c
        # Pour une question factuelle, un guide général est moins probant
        # que la fiche de l'entreprise ou la série statistique.
        if doc.get("kind") in {"policy", "guide"} and not keys & {
            "procedure",
            "orientation",
        }:
            score *= 0.65
        scores.append(score if informative & concepts(text) else 0)
    return _rank(docs, scores, k, MIN_SCORE)
