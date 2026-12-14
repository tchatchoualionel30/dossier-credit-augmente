"""Tests métier de la recherche sur les sources locales réelles du prototype."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from credit.engine import documents
from credit.retrieval import baseline, search
from evaluate import evaluate, metrics, read_questions

ROOT = Path(__file__).resolve().parents[1]


class Recherche(unittest.TestCase):
    def setUp(self):
        self.docs = documents("D01")

    def test_accents_abreviations_et_termes_voisins(self):
        for question, wanted in [
            ("Montant et durée du financement", "DEM"),
            ("CA de l'entreprise", "CPT"),
            ("Délai moyen de règlement des clients", "FLUX"),
            ("Quels justificatifs manquent ?", "PIECES"),
            ("Quelles sont les règles internes ?", "POL"),
            ("Que dit l'EBA ?", "EBA-INFO"),
            ("Quel indice Insee pour le secteur ?", "CL-IND"),
        ]:
            with self.subTest(question=question):
                self.assertEqual(search(self.docs, question, 1)[0]["id"], wanted)
        self.assertEqual(
            search(self.docs, "TRESORERIE"), search(self.docs, "trésorerie")
        )

    def test_perimetre_restreint_sans_autre_dossier(self):
        client = [d for d in self.docs if d["kind"] == "client"]
        self.assertEqual(search(client, "Conjoncture Insee"), [])
        self.assertEqual(search(self.docs, "Climat des affaires du bâtiment"), [])
        self.assertEqual(
            search(documents("D02"), "Climat des affaires du bâtiment")[0]["id"],
            "CL-BAT",
        )
        self.assertEqual(search(self.docs, "Climat des affaires dans les services"), [])
        self.assertEqual(
            search(documents("D03"), "Climat des affaires dans les services")[0]["id"],
            "CL-SER",
        )
        self.assertEqual(
            search(documents("D04"), "Climat des affaires du commerce")[0]["id"],
            "CL-COM",
        )

    def test_abstention_et_entrees_vides(self):
        for question in (
            "",
            "     ",
            "Des nouvelles ?",
            "Qui a gagné le match ?",
            "Faut-il approuver cette demande de crédit ?",
            "Quelle sera la trésorerie demain ?",
        ):
            with self.subTest(question=question):
                self.assertEqual(search(self.docs, question), [])
        self.assertEqual(search([], "EBA"), [])
        self.assertEqual(search(self.docs, "EBA", 0), [])
        self.assertEqual(search([{"id": "vide", "title": "", "text": ""}], "EBA"), [])

    def test_classement_deterministe_et_non_mutant(self):
        original = deepcopy(self.docs)
        for engine in (search, baseline):
            q = "Quel est le montant du devis ?"
            hits = engine(self.docs, q, k=2)
            self.assertEqual(len(hits), 2)
            self.assertEqual(hits, engine(self.docs[::-1], q, k=2))
            self.assertGreaterEqual(hits[0]["score"], hits[1]["score"])
            for hit in hits:
                self.assertEqual(set(hit), {"id", "score"})
                self.assertIn(hit["id"], {doc["id"] for doc in self.docs})
                self.assertTrue(0 < hit["score"] <= 1)
        self.assertEqual(self.docs, original)

    def test_pas_de_routage_par_identifiant(self):
        renamed = [dict(doc, id="fiche" + str(i)) for i, doc in enumerate(self.docs)]
        key = next(x["id"] for x in renamed if x["title"] == "Demande de financement")
        self.assertEqual(
            search(renamed, "Combien de mois dure le prêt demandé ?")[0]["id"], key
        )

    def test_definition_des_mesures(self):
        rows = [
            {"expected": "A", "s": {"rank": 1, "hits": [1]}},
            {"expected": "B", "s": {"rank": 2, "hits": [1, 2]}},
            {"expected": "C", "s": {"rank": 4, "hits": [1, 2, 3, 4]}},
            {"expected": "D", "s": {"rank": None, "hits": []}},
            {"expected": None, "s": {"rank": None, "hits": []}},
            {"expected": None, "s": {"rank": None, "hits": [1]}},
        ]
        self.assertEqual(
            metrics(rows, "s"),
            {
                "top1": 0.25,
                "top3": 0.5,
                "mrr": 0.4375,
                "abstention": 0.5,
                "false_abstention": 0.25,
            },
        )

    def test_couverture_annotations_et_mesures_recalculees(self):
        questions = read_questions()
        report = evaluate(questions)
        self.assertGreaterEqual(report["n_answerable"], 40)
        self.assertGreaterEqual(report["n_out_of_scope"], 10)
        self.assertEqual(report["n_cases"], 4)
        for case in ["D01", "D02", "D03", "D04"]:
            labels = {q["expected"] for q in questions if q["case_id"] == case}
            self.assertEqual(labels, {None} | {d["id"] for d in documents(case)})
        # Comparer les rangs aux indicateurs publiés sans exiger des scores
        # de similarité identiques au dernier chiffre entre plateformes.
        published = json.loads(
            (ROOT / "results/retrieval.json").read_text(encoding="utf-8")
        )
        for key in ("baseline", "hybrid", "corpus_sha256", "questions_sha256"):
            self.assertEqual(report[key], published[key])


if __name__ == "__main__":
    unittest.main()
