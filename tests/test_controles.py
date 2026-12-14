"""Recette R-04 sur cas fictifs et copies modifiées en mémoire, sans modèle."""
import unittest
from datetime import date
from itertools import product

from credit.engine import AS_OF, CASES, MAX_AGE, controls, documents, metrics


# Valeurs de recette arrêtées en revue du jeu d'exemple (voir docs/recette.md).
# Prêt, apport, devis, plan, écart signé en euros HT, ancienneté, alertes attendues.
MATRICE = {
    "D01": (180000, 60000, 225000, 240000, 15000, 19, {"balance"}),
    "D02": (98000, 22000, 120000, 120000, 0, 30, {"statement"}),
    "D03": (64000, 16000, 80000, 80000, 0, 11, set()),
    "D04": (135000, 35000, 170000, 170000, 0, 145, {"age", "schedule"}),
}
REFERENCES = {
    "balance": {"DEM", "PIECES", "POL"},
    "age": {"PIECES", "POL"},
    "statement": {"PIECES", "POL"},
    "schedule": {"PIECES", "POL"},
}


class RecetteControles(unittest.TestCase):
    def verifier(self, dossier, attendues):
        lignes = controls(dossier)
        self.assertCountEqual([c["code"] for c in lignes], list(REFERENCES))
        for ligne in lignes:
            self.assertIs(ligne["issue"], ligne["code"] in attendues, ligne["code"])
            self.assertTrue(ligne["detail"].strip())
            self.assertCountEqual(ligne["refs"], list(REFERENCES[ligne["code"]]))
        return {c["code"]: c for c in lignes if c["issue"]}

    def test_matrice_des_quatre_dossiers(self):
        for ident, (pret, apport, devis, plan, ecart, jours, alertes) in MATRICE.items():
            with self.subTest(dossier=ident):
                c = CASES[ident]
                self.assertEqual((c["amount"], c["equity"], c["quote"]), (pret, apport, devis))
                m = metrics(c)
                self.assertEqual((m["total"], m["gap"], m["age"]), (plan, ecart, jours))
                self.verifier(c, alertes)

    def test_sources_et_actions_des_alertes(self):
        termes = {
            "balance": ("15 000 €", "détail des postes"),
            "statement": ("relevés", "août à octobre 2026"),
            "age": ("145 jours", "devis récent"),
            "schedule": ("échéancier", "échéancier"),
        }
        for ident, ligne in MATRICE.items():
            with self.subTest(dossier=ident):
                pieces = {doc["id"]: doc for doc in documents(ident)}
                self.assertIn("R-04", pieces["POL"]["text"])
                self.assertIn("90 jours", pieces["POL"]["text"])
                self.assertIn(CASES[ident]["name"], pieces["DEM"]["text"])
                alertes = self.verifier(CASES[ident], ligne[-1])
                for code, alerte in alertes.items():
                    preuve, action = termes[code]
                    self.assertIn(preuve, alerte["detail"].lower())
                    self.assertIn(action, alerte["action"].lower())
                    self.assertIn(preuve, pieces["PIECES"]["text"].lower())
                    for ref in alerte["refs"]:
                        self.assertIn(pieces[ref]["kind"], {"client", "policy"})

    def test_ecart_signe_a_un_euro_et_compensation(self):
        essais = [
            ({"quote": 80001}, -1, "inférieur au devis de 1 €"),
            ({"quote": 80000}, 0, ""),
            ({"amount": 64001}, 1, "dépasse le devis de 1 €"),
            ({"equity": 15999}, -1, "inférieur au devis de 1 €"),
            ({"amount": 64001, "equity": 15999}, 0, ""),
        ]
        for changements, ecart, detail in essais:
            with self.subTest(changements=changements):
                c = dict(CASES["D03"], **changements)
                self.assertEqual(metrics(c)["gap"], ecart)
                alertes = self.verifier(c, {"balance"} if ecart else set())
                if ecart:
                    self.assertIn(detail, alertes["balance"]["detail"])

    def test_anciennete_devis_et_date_future(self):
        self.assertEqual(AS_OF, date(2026, 10, 31))
        self.assertEqual(MAX_AGE, 90)
        essais = [
            ("2026-11-01", -1, True),
            ("2026-10-31", 0, False),
            ("2026-08-03", 89, False),
            ("2026-08-02", 90, False),
            ("2026-08-01", 91, True),
        ]
        for jour, age, anomalie in essais:
            with self.subTest(jour=jour):
                c = dict(CASES["D03"], quote_date=jour)
                self.assertEqual(metrics(c)["age"], age)
                self.verifier(c, {"age"} if anomalie else set())

    def test_les_seize_combinaisons_des_quatre_controles(self):
        for ecart, perime, sans_releves, sans_echeancier in product((False, True), repeat=4):
            c = dict(CASES["D03"], quote=80001 if ecart else 80000,
                     quote_date="2026-08-01" if perime else "2026-08-02",
                     statement=not sans_releves, schedule=not sans_echeancier)
            cible = {"balance": ecart, "age": perime,
                     "statement": sans_releves, "schedule": sans_echeancier}
            with self.subTest(cible=cible):
                self.verifier(c, {code for code, ouvert in cible.items() if ouvert})

    def test_regularisation_sans_effacer_une_autre_alerte(self):
        self.verifier(dict(CASES["D01"], quote=240000), set())
        self.verifier(dict(CASES["D02"], statement=True), set())
        d04 = CASES["D04"]
        self.verifier(dict(d04, schedule=True), {"age"})
        self.verifier(dict(d04, quote_date="2026-10-30"), {"schedule"})
        self.verifier(dict(d04, quote_date="2026-10-30", schedule=True), set())

    def test_independance_des_indicateurs_financiers(self):
        # R-04 décrit les pièces. Une perte ou une baisse des ventes n'en change aucune.
        c = dict(CASES["D03"], sales=[100000, 50000], profit=[5000, -9000],
                 cash=[20000, 1000], days=[20, 98])
        self.verifier(c, set())


if __name__ == "__main__":
    unittest.main()
