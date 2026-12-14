"""Vérification et reconstruction du corpus public arrêté au 31 octobre 2026.

Aucune connexion par défaut. --en-ligne ne lit que les sept publications
listées ici et rejette les écarts avant toute réécriture du fichier local.
"""
import argparse
import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

PUBLIC = Path(__file__).resolve().parents[1] / "data" / "public.json"
ARRETE = date(2026, 10, 31)
MOIS = ["2025-11", "2025-12"] + [f"2026-{i:02}" for i in range(1, 11)]
INSEE = "https://www.insee.fr/fr/statistiques/"
BDF = "https://www.banque-france.fr/fr/statistiques/credit/"
EBA = (
    "https://www.eba.europa.eu/sites/default/files/document_library/Publications/Guidelines/2020/"
    "Guidelines%20on%20loan%20origination%20and%20monitoring/Translations/886682/"
    "Final%20Report%20on%20GL%20on%20loan%20origination%20and%20monitoring_COR_FR.pdf"
)
EMPREINTE_EBA = "1eff6422d9e081f9fad921208d949b64eda4a1979e678240e9de32e38fdac47e"

# Tableaux du 22 octobre. On conserve ce millésime au dixième de point.
CLIMAT = {
    "IND": ("Industrie", "dans l’industrie", "9093009",
            [98.2, 101.9, 104.9, 101.8, 99.7, 100.2, 102.2, 100.2, 101.1, 101.2, 101.3, 105.3]),
    "BAT": ("Bâtiment", "dans le bâtiment", "9094600",
            [95.8, 96.4, 97.0, 96.5, 96.6, 96.1, 96.4, 95.1, 95.7, 96.3, 96.3, 94.9]),
    "SER": ("Services", "dans les services", "9096273",
            [98.0, 97.9, 99.2, 99.0, 98.2, 95.7, 95.3, 96.2, 99.0, 99.1, 97.8, 99.3]),
    "COM": ("Commerce de détail et automobile",
            "dans le commerce de détail (commerce et réparation automobiles inclus)",
            "9094608", [97.2, 101.1, 98.7, 97.9, 98.1, 92.6, 89.0, 90.6, 96.4, 98.6, 95.8, 93.2]),
}
CHAMPS = {"id", "title", "text", "sector", "kind", "source", "url", "date", "period", "series"}


def fr(number):
    return f"{number:.1f}".replace(".", ",")


def corpus():
    rows = []
    for sector, (label, scope, code, series) in CLIMAT.items():
        previous, value = series[-2:]
        diff = value - previous
        direction = "hausse" if diff > 0 else "baisse"
        unit = "points" if abs(diff) >= 2 else "point"
        rows.append(dict(
            id="CL-" + sector, title=label + " · Climat des affaires", sector=sector, kind="climat",
            source="Insee", url=INSEE + code, date="2026-10-22", period="octobre 2026",
            text=(f"En France, le climat des affaires {scope} atteint {fr(value)} en octobre 2026, "
                  f"contre {fr(previous)} en septembre, soit une {direction} de {fr(abs(diff))} {unit}. "
                  "L’indice synthétise l’opinion des entreprises interrogées. Sa moyenne de longue période vaut 100."),
            series=[[month, point] for month, point in zip(MOIS, series, strict=True)]))
    rows.append(dict(
        id="BDF-TAUX", title="Coût des nouveaux crédits bancaires aux entreprises", sector="*", kind="credit",
        source="Banque de France", url=BDF + "financement-des-entreprises-2026-08",
        date="2026-10-08", period="août 2026", series=[],
        text=("En France, le taux annuel moyen des nouveaux crédits bancaires aux sociétés non financières "
              "s’établit à 3,66 % en août 2026, contre 3,75 % en juillet. Il atteint 3,71 % pour le groupe "
              "réunissant les PME et les entreprises de taille indéterminée. Ces moyennes provisoires "
              "couvrent plusieurs durées de prêt. Le taux proposé à une entreprise peut en différer.")))
    rows.append(dict(
        id="BDF-PME", title="Demandes et obtention de crédits des PME", sector="*", kind="acces",
        source="Banque de France", url=BDF + "acces-des-entreprises-au-credit-2026-q3",
        date="2026-10-20", period="3e trimestre 2026", series=[],
        text=("Au troisième trimestre 2026 en France, parmi les PME de 10 à 249 salariés autonomes "
              "dans leurs demandes de crédit, 19 % ont demandé un nouveau crédit d’investissement et "
              "7 % un crédit de trésorerie. Parmi les demandeuses de chaque catégorie, 96 % et 81 % "
              "respectivement ont obtenu plus de 75 % du montant sollicité, y compris les financements intégraux. "
              "L’enquête exclut les tirages sur des lignes préexistantes.")))
    rows.append(dict(
        id="EBA-INFO", title="Vérification des informations de l’entreprise", sector="*", kind="guide",
        source="EBA", url=EBA, date="2020-05-29", period="mai 2020", series=[],
        text=("Les orientations EBA/GL/2020/06, paragraphes 84 et 86 à 89, préconisent de documenter "
              "l’objet du financement, les flux de trésorerie, les engagements et les projections de l’entreprise. "
              "Vérifier que les pièces sont à jour. En cas de doute sur leur fiabilité, recouper les données avec "
              "l’emprunteur et, si nécessaire, avec des tiers dans le respect des règles de protection des données.")))
    return rows


def verifier(rows):
    expected = {r["id"]: r for r in corpus()}
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("Sept fiches attendues")
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) != CHAMPS:
            raise ValueError("Schéma public invalide")
        for field in CHAMPS - {"series"}:
            if not isinstance(r[field], str) or not r[field].strip():
                raise ValueError(f"Champ vide ou non textuel : {field}")
        key = r["id"]
        if key in seen or key not in expected:
            raise ValueError(f"Identifiant inconnu ou répété : {key}")
        seen.add(key)
        if date.fromisoformat(r["date"]) > ARRETE:
            raise ValueError(f"{key} : publication postérieure à la date d’arrêté")
        if r["kind"] == "climat":
            if [x[0] for x in r["series"]] != MOIS or any(type(x[1]) is not float for x in r["series"]):
                raise ValueError(f"{key} : mois ou type numérique incorrect")
        if r != expected[key]:
            altered = sorted(k for k in CHAMPS if r[k] != expected[key][k])
            raise ValueError(f"{key} : écart au millésime de référence sur {altered}")


class Texte(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def verifier_source(row, raw):
    key = row["id"]
    if key == "EBA-INFO":
        if hashlib.sha256(raw).hexdigest() != EMPREINTE_EBA:
            raise ValueError("Le PDF de l’EBA a changé. Relire la section 5.1 avant toute mise à jour.")
        return
    page = Texte()
    page.feed(raw.decode("utf-8-sig"))
    text = " ".join(" ".join(page.parts).replace("’", "'").split())
    if row["kind"] == "climat":
        found = re.search(r"Indicateur synthétique du climat des affaires (2026-10 .*)", text)
        if not found or "22/10/2026" not in text:
            raise ValueError(f"{key} : date ou tableau Insee introuvable")
        observations = re.findall(r"(\d{4}-\d{2}) (\d{1,3}[.,]\d+)(?= )", found[1])[:12]
        actual = [[m, float(v.replace(",", "."))] for m, v in reversed(observations)]
        if actual != row["series"]:
            raise ValueError(f"{key} : les valeurs mensuelles publiées ont changé")
        return
    if key == "BDF-TAUX":
        patterns = [r"Mise en ligne le 8 Octobre 2026",
                    r"nouveaux crédits bancaires \(3,66 %, après 3,75 % en juillet\)",
                    r"3,75 % à 3,71 % pour les PME et entreprises de taille indéterminée"]
    elif key == "BDF-PME":
        patterns = [r"Mise en ligne le 20 Octobre 2026", r"PME = 10 - 249 salariés",
                    r"crédits d'investissement .{0,80}T3 2026, atteignant 19 % pour les PME",
                    r"96 % des PME ayant demandé un prêt .{0,55}plus de 75 %",
                    r"crédits de trésorerie .{0,20}7 %, tant pour les PME",
                    r"83 % à 81 % pour les PME"]
    else:
        raise ValueError(f"Source inconnue {key}")
    for p in patterns:
        if not re.search(p, text, flags=re.IGNORECASE):
            raise ValueError(f"{key} : contrôle non satisfait pour {p!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--en-ligne", action="store_true", help="Comparer aux sept publications publiques")
    parser.add_argument("--ecrire", action="store_true", help="Recréer data/public.json à partir du millésime figé")
    args = parser.parse_args()
    rows = corpus() if args.ecrire else json.loads(PUBLIC.read_text(encoding="utf-8"))
    verifier(rows)
    if args.en_ligne:
        # Les URL viennent du référentiel interne validé. Aucun dossier n’est lu ou transmis.
        for r in corpus():
            req = Request(r["url"], headers={"User-Agent": "Mozilla/5.0 (compatible; VerificationDonnees/1.0)"})
            with urlopen(req, timeout=30) as response:
                verifier_source(r, response.read())
            print(f"{r['id']} : publication vérifiée")
    if args.ecrire:
        PUBLIC.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("7 fiches conformes, 48 observations mensuelles, aucune publication après le 31/10/2026.")


if __name__ == "__main__":
    main()
