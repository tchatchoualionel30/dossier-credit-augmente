# Peut-on retrouver la bonne fiche sans répondre hors sujet ?

La recherche est mesurée sur **60 questions couvertes et 20 questions hors périmètre** réparties entre 4 dossiers. Une seule fiche de référence est annotée par question couverte. Chaque classement s'appuie exclusivement sur les documents disponibles pour le dossier indiqué.

| Recherche | Top 1 | Top 3 | MRR | Abstention hors périmètre | Abstention à tort |
|---|---:|---:|---:|---:|---:|
| Mots seuls | 76,7 % | 86,7 % | 0,817 | 40,0 % | 8,3 % |
| Mots, caractères et lexique | 95,0 % | 100,0 % | 0,975 | 95,0 % | 0,0 % |

- **Top 1 et Top 3** mesurent la présence de la source attendue en tête ou dans les trois premières fiches, sur les 60 questions couvertes. Une abstention compte comme un échec.
- **MRR** est la moyenne des inverses des rangs sur ces mêmes questions. Une fiche absente du classement reçoit zéro. Le rang est calculé sur la liste complète.
- **Abstention hors périmètre** mesure la part des 20 questions non couvertes pour lesquelles aucune fiche n'est proposée. L'abstention à tort porte sur les 60 questions couvertes.

## Méthode

La référence utilise le cosinus TF-IDF sur les mots du titre, du texte et du nom de la source, après normalisation des accents et suppression des mots courants. Elle s'abstient uniquement en l'absence de recouvrement.

La variante hybride associe 62 % de similarité sur les mots et les paires de mots à 38 % sur les fragments de trois à cinq caractères. Un lexique français commun aux fiches et aux requêtes rapproche notamment CA et chiffre d'affaires, ou encaissement et délai client. Un thème doit être partagé et le score doit atteindre 0,100. Les guides et procédures reçoivent un coefficient de 0,65 si aucune orientation ou consigne n'est demandée. Des contrôles lexicaux supplémentaires écartent certaines demandes de décision, de prévision, de données personnelles ou de secteur non couvert. Les scores ne sont pas des probabilités.

L'écart avec la référence agrège plusieurs changements, dont les règles d'abstention. Il ne permet pas d'attribuer le résultat à une seule composante.

## Cas à examiner

| Dossier | Question | Attendu | Premier résultat |
|---|---|---|---|
| D03 | Que sait-on de l’accès des PME aux financements bancaires ? | BDF-PME | BDF-TAUX |
| D04 | Des écarts entre les justificatifs sont-ils signalés au dossier ? | PIECES | POL |
| D04 | Quelle marche à suivre le référentiel interne prescrit-il si une pièce manque ? | POL | PIECES |
| D01 | Quel chiffre d’affaires est réalisé en dehors de France ? | Aucune | CPT |

## Portée et limites

Le [jeu annoté](../data/questions.json) est un banc de régression conçu à la main pour ce corpus. Le vocabulaire et les cas de test ont été conçus ensemble. Il n'y a pas de validation externe ni d'échantillon de demandes réelles. Des expressions ambiguës peuvent activer une règle inappropriée. Une recherche lexicale peut rater une paraphrase, ignorer une négation ou classer une fiche proche dont le contenu ne suffit pas. Les demandes portant sur plusieurs sources exigent une revue séparée.

Ce test évalue la sélection documentaire, sans génération de texte, validation juridique, mesure d'exactitude des réponses du modèle ni décision de crédit. Le filtrage des droits et du dossier est une responsabilité de l'appelant.

## Reproduire

Depuis la racine du dépôt, exécuter `python evaluate.py`. Le script relit les dossiers et les questions, puis régénère ce rapport et le [détail des rangs, scores et empreintes](../results/retrieval.json). Les règles et les poids figurent dans [le moteur de recherche](../credit/retrieval.py).
