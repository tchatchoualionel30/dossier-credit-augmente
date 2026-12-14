"""Tests hors ligne du millésime et de la séparation des périmètres."""
import json
import unittest

from tools.verifier_sources import PUBLIC, corpus, verifier, verifier_source


class SourcesPubliques(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(PUBLIC.read_text(encoding="utf-8"))

    def test_instantane_et_temoin(self):
        verifier(self.rows)
        self.assertEqual(self.rows, corpus())
        climat = [r for r in self.rows if r["kind"] == "climat"]
        self.assertEqual(sum(len(r["series"]) for r in climat), 48)
        variation = {r["sector"]: round(r["series"][-1][1] - r["series"][-2][1], 1)
                     for r in climat}
        self.assertEqual(variation, {"IND": 4.0, "BAT": -1.4, "SER": 1.5, "COM": -2.6})

    def test_publication_hors_arrete(self):
        self.rows[4]["date"] = "2026-11-12"
        with self.assertRaisesRegex(ValueError, "postérieure"):
            verifier(self.rows)

    def test_revision_millesime_anterieur(self):
        self.rows[3]["series"][-2][1] = 94.4  # Ancien millésime de septembre.
        with self.assertRaisesRegex(ValueError, "millésime"):
            verifier(self.rows)

    def test_doublon(self):
        self.rows[1] = self.rows[0]
        with self.assertRaisesRegex(ValueError, "répété"):
            verifier(self.rows)

    def test_tableau_et_mois_manquant(self):
        row = self.rows[0]
        heading = "22/10/2026 Indicateur synthétique du climat des affaires "
        cells = [f"<tr><td>{m}</td><td>{v}</td></tr>" for m,v in reversed(row["series"])]
        verifier_source(row, (heading + "".join(cells) + " fin").encode())
        with self.assertRaisesRegex(ValueError, "mensuelles"):
            verifier_source(row, (heading + "".join(cells[:-1]) + " fin").encode())

    def test_documents_incomplets(self):
        for row in self.rows[4:]:
            with self.subTest(id=row["id"]), self.assertRaises(ValueError):
                verifier_source(row, b"Document incomplet")


if __name__ == "__main__":
    unittest.main()
