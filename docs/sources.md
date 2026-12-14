# Conjoncture et information de crédit

Le [corpus local](../data/public.json) reconstitue l’information publiée au **31 octobre 2026**. Les sept fiches servent à préparer l’entretien avec l’entreprise. Elles n’établissent ni la solvabilité d’un emprunteur ni le tarif qu’une banque lui proposerait.

## Climat des affaires en France

Chaque fiche reprend les douze observations mensuelles de novembre 2025 à octobre 2026, dans l’ordre chronologique. Les valeurs sont celles du premier tableau intitulé « Indicateur synthétique du climat des affaires » dans les quatre publications du 22 octobre 2026. La moyenne de longue période vaut 100. Les écarts mensuels ci-dessous résultent de la soustraction des indices affichés au dixième.

| Fiche | Publication Insee | Septembre | Octobre | Écart en points |
|---|---|---:|---:|---:|
| CL-IND | [Industrie, n° 253](https://www.insee.fr/fr/statistiques/9093009) | 101,3 | 105,3 | +4,0 |
| CL-BAT | [Bâtiment, n° 254](https://www.insee.fr/fr/statistiques/9094600) | 96,3 | 94,9 | −1,4 |
| CL-SER | [Services, n° 256](https://www.insee.fr/fr/statistiques/9096273) | 97,8 | 99,3 | +1,5 |
| CL-COM | [Commerce de détail, commerce et réparation automobiles, n° 255](https://www.insee.fr/fr/statistiques/9094608) | 95,8 | 93,2 | −2,6 |

L’indicateur synthétise des réponses d’entreprises à une enquête d’opinion. Une variation de quatre points ne mesure aucune variation de chiffre d’affaires. La série COM couvre aussi l’automobile. Une entreprise de commerce de gros nécessiterait un autre indicateur.

Le millésime compte. Par exemple, la [publication du 24 septembre sur le commerce de détail](https://www.insee.fr/fr/statistiques/9054709) affichait 94,4 pour septembre. La publication d’octobre révise cette valeur à 95,8. Les deux mois comparés proviennent donc du même tableau d’octobre.

## Crédit bancaire en France

**BDF-TAUX** reprend les tableaux 1 et 2 de [Financement des entreprises, août 2026](https://www.banque-france.fr/fr/statistiques/credit/financement-des-entreprises-2026-08), publié le 8 octobre. Le coût annuel moyen des nouveaux crédits bancaires aux sociétés non financières atteint 3,66 % en août contre 3,75 % en juillet, toutes durées confondues. Le groupe réunissant les PME et les entreprises de taille indéterminée affiche 3,71 %. Le taux de 3,73 % publié pour l’ensemble des financements inclut aussi les titres de dette. Les valeurs d’août sont provisoires. La [publication de septembre](https://www.banque-france.fr/fr/statistiques/credit/financement-des-entreprises-2026-09) date du 12 novembre, après l’arrêté. Ses révisions sont exclues.

**BDF-PME** s’appuie sur les graphiques 1 à 4 de [l’enquête sur l’accès des entreprises au crédit au troisième trimestre 2026](https://www.banque-france.fr/fr/statistiques/credit/acces-des-entreprises-au-credit-2026-q3), publiée le 20 octobre. Le champ PME couvre ici les entreprises de 10 à 249 salariés autonomes dans leurs demandes de financement.

| Nouveau crédit | Part des PME interrogées ayant déposé une demande | Part des demandeuses ayant obtenu plus de 75 % du montant, financement intégral compris |
|---|---:|---:|
| Investissement | 19 % | 96 % |
| Trésorerie | 7 % | 81 % |

Le second dénominateur dépend de la catégorie de prêt. Les tirages sur des lignes préexistantes sont exclus. Les chiffres ne sont pas corrigés des variations saisonnières. Appliquer le taux de 96 % comme probabilité d’acceptation d’un dossier individuel serait une erreur.

## Vérification documentaire

**EBA-INFO** résume la section 5.1 des [orientations EBA/GL/2020/06 en français](https://www.eba.europa.eu/sites/default/files/document_library/Publications/Guidelines/2020/Guidelines%20on%20loan%20origination%20and%20monitoring/Translations/886682/Final%20Report%20on%20GL%20on%20loan%20origination%20and%20monitoring_COR_FR.pdf), paragraphes 84 et 86 à 89. Le 29 mai 2020 est la date portée sur les orientations initiales. L’[Autorité bancaire européenne](https://www.eba.europa.eu/activities/single-rulebook/regulatory-activities/credit-risk/guidelines-loan-origination-and-monitoring) distingue cette publication de la date d’application.

Le professionnel vérifie la pertinence et l’actualité des pièces, rapproche les informations incohérentes et documente les justificatifs à recueillir. Le prototype ne déduit aucun seuil d’octroi de cette source. La fiche est une aide à la lecture. Elle ne constitue pas un contrôle exhaustif de conformité.

## Reproduction et contrôle

Le champ `date` correspond à la publication. Le champ `period` indique la période observée ou, pour le guide, son mois de publication. Les fiches de portée générale portent le code `*` et une série vide. Les seuls couples date et valeur de `series` sont des indices Insee, en points.

Depuis la racine du dépôt, Python 3.11 ou supérieur suffit pour ces commandes.

| Commande | Effet |
|---|---|
| `python tools/verifier_sources.py` | Compare les sept fiches au relevé figé, vérifie le schéma, les mois et la date limite. |
| `python tools/verifier_sources.py --en-ligne` | Relit les sept publications officielles sans envoyer de données de dossier. |
| `python tools/verifier_sources.py --ecrire` | Reconstruit uniquement `data/public.json` à partir du relevé figé. |
| `python -m unittest discover -s tests -p test_sources_publiques.py -v` | Exécute les tests de cohérence et de rejet hors ligne. |

Le [vérificateur](../tools/verifier_sources.py) conserve les chiffres du millésime et les synthèses éditoriales. En mode connecté, il compare les 48 observations aux tableaux de l’Insee, vérifie les dates et les passages chiffrés de la Banque de France, puis compare l’empreinte SHA-256 du PDF de l’EBA à celle de la version examinée. L’interprétation du texte du guide relève d’une lecture humaine. Une modification de mise en page peut provoquer une alerte même à chiffres inchangés. Relire la publication concernée avant de modifier le relevé de référence. Les deux options peuvent être combinées pour imposer ce contrôle avant la reconstruction.
