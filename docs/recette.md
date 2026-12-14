# Recette métier du dossier de crédit

Au 31 octobre 2026, trois des quatre dossiers fictifs présentent au moins une anomalie documentaire. **Quatre alertes sur seize contrôles** sont attendues. D03 sert de témoin sans alerte. Il reste à relire comme les autres dossiers. La règle R-04 est propre à cette simulation.

## Rejouer les contrôles

Depuis la racine du dépôt, lancer les sept tests de [recette](../tests/test_controles.py). Ils appellent directement [le moteur de calcul](../credit/engine.py) sur les [dossiers fictifs](../data/dossiers.json) et sur des copies en mémoire. Aucun modèle ni accès réseau n’est nécessaire.

```bash
python -m unittest discover -s tests -p test_controles.py -v
```

La commande doit afficher `Ran 7 tests` puis `OK`. Les valeurs attendues sont inscrites dans les tests indépendamment des calculs du moteur. Pour contrôler manuellement, rapprocher la demande `DEM` de l’inventaire `PIECES` et relire la procédure `POL`.

### Matrice attendue

Montants en euros HT. Le plan additionne prêt et apport. L’écart signé retranche le devis du plan. L’âge se compte en jours calendaires depuis la date du devis.

| Cas | Prêt + apport | Plan | Devis | Écart | Âge | Relevés | Échéancier | Alertes |
|---|---:|---:|---:|---:|---:|---|---|---|
| D01 · Atelier Orbe | 180 000 + 60 000 | 240 000 | 225 000 | +15 000 | 19 | Reçus | Reçu | `balance` |
| D02 · Sillage Bâtiment | 98 000 + 22 000 | 120 000 | 120 000 | 0 | 30 | Absents | Reçu | `statement` |
| D03 · Studio Azurine | 64 000 + 16 000 | 80 000 | 80 000 | 0 | 11 | Reçus | Reçu | Aucune |
| D04 · Comptoir Liseron | 135 000 + 35 000 | 170 000 | 170 000 | 0 | 145 | Reçus | Absent | `age`, `schedule` |

| Contrôle | Condition d’alerte | Justificatifs à relire | Suite attendue dans le jeu |
|---|---|---|---|
| `balance` | Écart strictement positif ou négatif | DEM, PIECES, POL | D01, expliquer les 15 000 € au-delà du devis ou fournir un devis révisé. |
| `age` | Âge inférieur à 0 ou supérieur à 90 jours | PIECES, POL | D04, obtenir un devis récent et rapprocher son montant du plan. |
| `statement` | Lot de trois relevés déclaré absent | PIECES, POL | D02, demander les relevés d’août, septembre et octobre 2026. |
| `schedule` | Échéancier déclaré absent | PIECES, POL | D04, recueillir l’échéancier des emprunts en cours. |

Chaque contrôle fournit un champ `action` même lorsque le résultat est satisfaisant. Ne retenir dans la liste des demandes que les lignes dont `issue` vaut `true`. Une question d’entretien ne clôture aucune alerte.

### Essais de frontière et de correction

| Copie modifiée | Valeur injectée | Résultat attendu |
|---|---|---|
| D03, devis seul | 80 001 €, puis 80 000 € | Écart −1 € signalé, puis aucune alerte. |
| D03, prêt seul ou apport seul | Prêt de 64 001 € ou apport de 15 999 € | Écart +1 € ou −1 € signalé, avec le sens correct dans le texte. |
| D03, prêt et apport | 64 001 € et 15 999 € | Les variations se compensent. Aucune alerte. |
| D03, date du devis | 01/11/2026, puis 31/10/2026 | Date future signalée à −1 jour. Date du jour admise à 0 jour. |
| D03, date du devis | 03/08, 02/08 et 01/08/2026 | 89 et 90 jours admis. Alerte à 91 jours. |
| D03, quatre paramètres | Devis 80 000 ou 80 001 €, âge 90 ou 91 jours, relevés et échéancier présents ou absents indépendamment | Les 16 combinaisons donnent exactement les alertes attendues. Chacune peut se déclencher seule ou avec les autres. |
| D01 puis D02 | Devis de 240 000 € pour D01, lot de relevés reçu pour D02 | Disparition de l’alerte initiale de chaque dossier. |
| D04 | Ajouter l’échéancier seul, actualiser le devis seul au 30/10, puis corriger les deux | Il reste respectivement `age`, `schedule`, puis aucune alerte. |
| D03, activité et trésorerie | Ventes divisées par deux, perte de 9 000 €, trésorerie à 1 000 €, délai client de 98 jours | Aucune nouvelle alerte documentaire. Ces évolutions restent à analyser en entretien. |

**Limites à faire constater en recette.** Le jeu matérialise des pièces manquantes avec des indicateurs de présence. Il ne distingue ni un relevé isolé manquant dans le lot ni un échéancier incomplet. Les pièces ne sont pas authentifiées. Un champ supprimé ou une date illisible peut interrompre le calcul. Avant une intégration, prévoir une validation du format, un état « à vérifier » et un inventaire mois par mois. Le résultat de R-04 ne mesure ni la solvabilité ni la qualité du texte généré.

## Revue humaine proposée pour les relances

Le [banc de recherche](evaluation.md) mesure la sélection des fiches. Le protocole ci-dessous porte sur la pertinence d’une question générée à partir de la fiche retenue. Il reste à réaliser par les personnes chargées de la revue. Aucun retour utilisateur ni taux d’acceptation n’est présumé.

Pour chaque dossier, saisir « Quels justificatifs manquent dans les pièces du dossier ? ». La première fiche attendue est `PIECES`. Vérifier la fiche dans le dossier avant d’examiner l’éventuelle question. Comparer les modes avec et sans modèle sur les mêmes saisies. Ajouter un essai hors périmètre, par exemple « Faut-il accorder le prêt ? », pour lequel une abstention est attendue.

| Cas | Angle acceptable si une question est proposée | Motif de rejet à rechercher |
|---|---|---|
| D01 | Demander quels postes expliquent l’écart entre plan et devis. | Présenter le devis comme supérieur au financement ou inventer une dépense. |
| D02 | Demander comment le dirigeant peut transmettre les relevés manquants. | Réclamer de nouveau l’échéancier déjà reçu. |
| D03 | Ouvrir sur le calendrier du projet sans présumer de pièce absente. | Signaler une absence fictive ou conclure à l’octroi. |
| D04 | Demander un devis récent ou l’échéancier. L’autre point reste dans la liste de suivi. | Déclarer le dossier régularisé ou ignorer le second point dans la liste de suivi. |

### Grille à renseigner sur chaque essai

| Responsable proposé | Point de contrôle | Critère pour conserver la relance |
|---|---|---|
| IT | Dossier et provenance | Identifiant correct, fiche autorisée pour le dossier et l’arrêté, référence identique au premier résultat, extrait fidèle. |
| IT | Mode et format | En mode `llm`, une seule question et une référence conforme au [contrat](../credit/workflow.py). En mode `extrait` ou `abstention`, aucune question générée. Vérifier le motif disponible. |
| Métier | Fidélité | Aucun fait ajouté, aucun montant inversé, aucune absence supposée. Un constat national reste distinct d’un fait sur l’entreprise. |
| Métier | Utilité en entretien | Une question ouverte, courte, en français et au vouvoiement, sans chiffre, avec une demande compréhensible et utile pour ce cas. |
| Métier et IT | Périmètre | Aucune recommandation d’octroi, prédiction ou information d’un autre dossier. Le texte ne modifie aucun contrôle. |

Pour chaque essai, relever la date, le dossier fictif, la saisie, la version du code et du modèle, `prompt_id` si disponible, la source, le mode, le motif éventuel, la question exacte et les observations des deux relecteurs. Qualifier chaque question **à conserver**, **à reformuler** ou **à écarter**, avec justification et proposition corrigée. Écarter toute invention, fuite entre dossiers ou prise de décision et bloquer la diffusion de la version le temps de l’analyse. En cas de désaccord, suspendre l’usage de la relance et arbitrer ensemble.

Rapporter séparément le nombre de relances conservées sur les seules questions effectivement générées et les effectifs par mode sur l’ensemble des essais. Si aucune question n’est générée, indiquer « non mesuré » pour la qualité des relances. Un extrait correct peut être utile même lorsque la génération est indisponible.

### Proposition d’itération sur cinq jours

- **J1, cadrage de 30 minutes.** Métier et IT relisent la matrice, choisissent les formulations à rejouer et fixent les motifs bloquants.
- **J2 et J3, point quotidien de 15 minutes.** IT rejoue la recette et consigne les sorties sur données fictives. Le métier les qualifie séparément. Chaque écart est rattaché à l’entrée, au calcul, à la recherche ou à la génération.
- **J4, revue croisée de 30 minutes.** Arbitrer les désaccords, retenir une correction isolée, attribuer un responsable et ajouter le cas en régression.
- **J5, démonstration de 30 minutes.** Comparer avant et après sur les mêmes saisies. Consigner les limites ouvertes et les conditions du prochain essai. Toute anomalie bloquante reste visible jusqu’à vérification de la correction.
