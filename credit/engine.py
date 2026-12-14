"""Données, calculs et contrôles documentaires, indépendants du modèle."""
from datetime import date
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
AS_OF = date(2026, 10, 31)
SECTOR = {"IND":"Industrie", "SER":"Services", "BAT":"Bâtiment", "COM":"Commerce de détail"}
MAX_AGE = 90


def read(file):
    return json.loads((ROOT / file).read_text(encoding="utf-8-sig"))


CASES = {c['id']:c for c in read('data/dossiers.json')}


def fr(number, digits=0):
    return f"{number:,.{digits}f}".replace(",", " ").replace(".", ",")


def euros(amount):
    return f"{fr(amount)} €"


def metrics(c):
    old, new = c['sales']
    margins = [round(100*p/s, 2) for p,s in zip(c['profit'], c['sales'])]
    return dict(total=c['amount']+c['equity'], gap=c['amount']+c['equity']-c['quote'],
                growth=round((new-old)*100/old,2), margins=margins,
                delta_cash=c['cash'][1]-c['cash'][0], delta_days=c['days'][1]-c['days'][0],
                age=(AS_OF - date.fromisoformat(c['quote_date'])).days)


def controls(c):
    m = metrics(c)
    gap = m['gap']
    status = []
    def add(code,title,flag,description,action,sources):
        status.append(dict(code=code,title=title,issue=flag,detail=description,action=action,refs=sources))
    mismatch = f"Le plan de financement {'dépasse le devis de' if gap > 0 else 'est inférieur au devis de'} {euros(abs(gap))}."
    add('balance','Plan et devis',gap!=0,
        mismatch if gap else "Le prêt et l’apport couvrent exactement le devis.",
        "Demander un devis actualisé ou le détail des postes qui expliquent cet écart.",['DEM','PIECES','POL'])
    age=m['age']
    add('age','Validité du devis',age>MAX_AGE or age<0,
        f"Devis daté du {date.fromisoformat(c['quote_date']):%d/%m/%Y} ({age} jours).",
        "Obtenir un devis récent et vérifier le montant.", ['PIECES','POL'])
    add('statement','Relevés bancaires',not c['statement'],
        "Les trois relevés sont présents." if c['statement'] else "Les relevés des trois derniers mois manquent.",
        "Demander les relevés d’août à octobre 2026.",['PIECES','POL'])
    add('schedule','Échéancier des emprunts',not c['schedule'],
        "L’échéancier est joint." if c['schedule'] else "L’échéancier des emprunts en cours manque.",
        "Recueillir l’échéancier auprès du dirigeant.",['PIECES','POL'])
    return status


def documents(case_id):
    c = CASES[case_id]
    m = metrics(c)
    docs = []
    def insert(code,title,text,kind='client'):
        docs.append(dict(id=code,title=title,text=text,sector=c['sector'],kind=kind,
            source='Politique fictive' if kind=='policy' else c['name']+' · simulation',
            url='',date=AS_OF.isoformat(),period='31 octobre 2026',series=[]))

    insert('DEM','Demande de financement',
           f"{c['name']} • {c['activity']}. Objet du projet : {c['project']}. Montant du prêt demandé : {euros(c['amount'])}. "
           f"Durée : {c['months']} mois. Apport personnel annoncé : {euros(c['equity'])}. Plan de financement total : {euros(m['total'])} HT.")
    insert('CPT','Comptes annuels et activité',
           ' '.join(f"Exercice {2024+i} : chiffre d’affaires {euros(c['sales'][i])}, résultat d’exploitation {euros(c['profit'][i])}, "
                    f"marge d’exploitation {fr(m['margins'][i],1)} %." for i in [0,1])
           +f" Évolution des ventes : {fr(m['growth'],1)} % sur un an.")
    insert('FLUX','Trésorerie et encaissements',
           ' '.join(f"Au 31 décembre {2024+i} : trésorerie disponible {euros(c['cash'][i])}, délai moyen de paiement des clients {c['days'][i]} jours." for i in [0,1])
           + " Ces données proviennent des clôtures annuelles et de la balance clients.")
    insert('PIECES','Inventaire des justificatifs',
           f"Comptes annuels reçus. Devis du {date.fromisoformat(c['quote_date']):%d/%m/%Y} : {euros(c['quote'])} HT. "
           f"Relevés bancaires des trois derniers mois : {'reçus' if c['statement'] else 'absents'}. "
           f"Échéancier des emprunts : {'reçu' if c['schedule'] else 'absent'}. "
           + ' '.join(x['detail'] for x in controls(c) if x['issue'] and x['code'] in ('balance','age')))
    insert('POL','Politique interne de vérification • simulation',
           f"Règle fictive R-04. Comparer les montants hors taxes, signaler tout écart entre prêt plus apport et devis. "
           f"Vérifier la date du devis ({MAX_AGE} jours maximum), les trois derniers relevés et l’échéancier des emprunts. "
           "En cas de pièce absente ou contradictoire, suspendre la finalisation et demander un justificatif. La relecture humaine est obligatoire.",'policy')
    for p in read('data/public.json'):
        if p['sector'] in ('*', c['sector']) and date.fromisoformat(p['date']) <= AS_OF:
            docs.append(p)
    if len({x['id'] for x in docs}) != len(docs):
        raise ValueError("Identifiant de pièce en double")
    return docs
