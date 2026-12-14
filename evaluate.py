"""Évaluation reproductible de la recherche seule, sans modèle génératif ni réseau."""

import json
from hashlib import sha256
from pathlib import Path

from credit.engine import documents
from credit.retrieval import MIN_SCORE, WORD_WEIGHT, baseline, search

ROOT = Path(__file__).resolve().parent


def read_questions():
    questions = json.loads((ROOT / "data/questions.json").read_text(encoding="utf-8"))
    queries = [item["query"].strip().casefold() for item in questions]
    if not all(queries) or len(set(queries)) != len(queries):
        raise ValueError("Questions vides ou répétées")
    return questions


def metrics(details, key):
    answerable = [x for x in details if x["expected"] is not None]
    unknown = [x for x in details if x["expected"] is None]
    if not answerable or not unknown:
        raise ValueError("Le banc de test doit couvrir les deux types de question")
    ranks = [x[key]["rank"] for x in answerable]
    return {
        "top1": sum(r == 1 for r in ranks) / len(answerable),
        "top3": sum(r is not None and r <= 3 for r in ranks) / len(answerable),
        "mrr": sum(1 / r for r in ranks if r is not None) / len(answerable),
        "abstention": sum(not x[key]["hits"] for x in unknown) / len(unknown),
        "false_abstention": sum(not x[key]["hits"] for x in answerable)
        / len(answerable),
    }


def fingerprint(value):
    canonical = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return sha256(canonical.encode()).hexdigest()


def evaluate(questions):
    corpus = {
        name: documents(name) for name in sorted({q["case_id"] for q in questions})
    }
    details = []
    for q in questions:
        row = dict(q)
        available = corpus[q["case_id"]]
        ids = {doc["id"] for doc in available}
        if q["expected"] is not None and q["expected"] not in ids:
            raise ValueError(f"Référence absente du dossier {q}")
        for key, retrieve in [("baseline", baseline), ("hybrid", search)]:
            # Le rang réciproque utilise la liste entière, même au-delà de trois.
            hits = retrieve(available, q["query"], k=len(available))
            retrieved = [hit["id"] for hit in hits]
            if not set(retrieved) <= ids or len(retrieved) != len(set(retrieved)):
                raise AssertionError(
                    "Une source externe ou dupliquée figure dans le classement"
                )
            expected = q["expected"]
            rank = retrieved.index(expected) + 1 if expected in retrieved else None
            row[key] = {"rank": rank, "hits": hits}
        details.append(row)
    result = {
        "n_answerable": sum(q["expected"] is not None for q in questions),
        "n_out_of_scope": sum(q["expected"] is None for q in questions),
        "n_cases": len(corpus),
        "questions_sha256": fingerprint(questions),
        "corpus_sha256": fingerprint(corpus),
        "baseline": metrics(details, "baseline"),
        "hybrid": metrics(details, "hybrid"),
        "details": details,
    }
    return result


def display(value, percent=False):
    return (f"{100 * value:.1f} %" if percent else f"{value:.3f}").replace(".", ",")


def markdown(result):
    n, m = result["n_answerable"], result["n_out_of_scope"]
    lines = [
        "# Peut-on retrouver la bonne fiche sans répondre hors sujet ?",
        "",
        (
            f"La recherche est mesurée sur **{n} questions couvertes et {m} questions hors périmètre** "
            f"réparties entre {result['n_cases']} dossiers. Une seule fiche de référence est annotée par "
            "question couverte. Chaque classement s'appuie exclusivement sur les documents disponibles pour le dossier indiqué."
        ),
        "",
        "| Recherche | Top 1 | Top 3 | MRR | Abstention hors périmètre | Abstention à tort |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for key, label in (
        ("baseline", "Mots seuls"),
        ("hybrid", "Mots, caractères et lexique"),
    ):
        values = [
            display(result[key][k], k != "mrr")
            for k in ("top1", "top3", "mrr", "abstention", "false_abstention")
        ]
        lines.append("| " + " | ".join([label, *values]) + " |")
    lines += [
        "",
        (
            f"- **Top 1 et Top 3** mesurent la présence de la source attendue en tête ou dans les trois "
            f"premières fiches, sur les {n} questions couvertes. Une abstention compte comme un échec."
        ),
        (
            "- **MRR** est la moyenne des inverses des rangs sur ces mêmes questions. Une fiche absente "
            "du classement reçoit zéro. Le rang est calculé sur la liste complète."
        ),
        (
            f"- **Abstention hors périmètre** mesure la part des {m} questions non couvertes pour lesquelles "
            f"aucune fiche n'est proposée. L'abstention à tort porte sur les {n} questions couvertes."
        ),
        "",
        "## Méthode",
        "",
        (
            "La référence utilise le cosinus TF-IDF sur les mots du titre, du texte et du nom de la source, après normalisation "
            "des accents et suppression des mots courants. Elle s'abstient uniquement en l'absence de recouvrement."
        ),
        "",
        (
            f"La variante hybride associe {round(100 * WORD_WEIGHT)} % de similarité sur les mots et les paires de mots "
            f"à {round(100 * (1 - WORD_WEIGHT))} % sur les fragments de trois à cinq caractères. Un lexique français "
            "commun aux fiches et aux requêtes rapproche notamment CA et chiffre d'affaires, ou encaissement et "
            f"délai client. Un thème doit être partagé et le score doit atteindre {display(MIN_SCORE)}. "
            "Les guides et procédures reçoivent un coefficient de 0,65 si aucune orientation ou consigne n'est demandée. "
            "Des contrôles lexicaux supplémentaires écartent certaines demandes de décision, de prévision, "
            "de données personnelles ou de secteur non couvert. Les scores ne sont pas des probabilités."
        ),
        "",
        (
            "L'écart avec la référence agrège plusieurs changements, dont les règles d'abstention. "
            "Il ne permet pas d'attribuer le résultat à une seule composante."
        ),
        "",
        "## Cas à examiner",
        "",
    ]
    errors = []
    for item in result["details"]:
        expected = item["expected"]
        hits = item["hybrid"]["hits"]
        actual = hits[0]["id"] if hits else None
        if actual != expected:
            errors.append(
                (
                    item["case_id"],
                    item["query"],
                    expected or "Aucune",
                    actual or "Abstention",
                )
            )
    if errors:
        lines += [
            "| Dossier | Question | Attendu | Premier résultat |",
            "|---|---|---|---|",
        ]
        lines += ["| " + " | ".join(values) + " |" for values in errors]
    else:
        lines.append(
            "Aucune erreur de première position ou d'abstention sur ce jeu. "
            "De nouvelles formulations indépendantes restent nécessaires pour estimer la généralisation."
        )
    lines += [
        "",
        "## Portée et limites",
        "",
        (
            "Le [jeu annoté](../data/questions.json) est un banc de régression conçu à la main pour ce corpus. "
            "Le vocabulaire et les cas de test ont été conçus ensemble. Il n'y a pas de validation externe ni "
            "d'échantillon de demandes réelles. Des expressions ambiguës peuvent activer une règle inappropriée. "
            "Une recherche lexicale peut rater une paraphrase, ignorer une négation ou classer une fiche proche "
            "dont le contenu ne suffit pas. Les demandes portant sur plusieurs sources exigent une revue séparée."
        ),
        "",
        (
            "Ce test évalue la sélection documentaire, sans génération de texte, validation juridique, "
            "mesure d'exactitude des réponses du modèle ni décision de crédit. Le filtrage des droits et du dossier "
            "est une responsabilité de l'appelant."
        ),
        "",
        "## Reproduire",
        "",
        (
            "Depuis la racine du dépôt, exécuter `python evaluate.py`. Le script relit les dossiers et les questions, "
            "puis régénère ce rapport et le [détail des rangs, scores et empreintes](../results/retrieval.json). "
            "Les règles et les poids figurent dans [le moteur de recherche](../credit/retrieval.py)."
        ),
    ]
    return "\n".join(lines) + "\n"


def main():
    report = evaluate(read_questions())
    for directory in ("docs", "results"):
        (ROOT / directory).mkdir(exist_ok=True)
    (ROOT / "results/retrieval.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (ROOT / "docs/evaluation.md").write_text(markdown(report), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "details"}, indent=2))


if __name__ == "__main__":
    main()
