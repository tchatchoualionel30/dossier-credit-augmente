# Folio · Dossier crédit augmenté

**Le dirigeant demande 180 000 € et apporte 60 000 €. Pourquoi le devis affiche-t-il 225 000 € ?** Folio aide un conseiller professionnel à préparer cette question. Il rapproche les pièces, situe l’entreprise dans son secteur et propose une relance que le conseiller peut retenir ou écarter. La décision de crédit reste hors du périmètre.

[**Ouvrir la démo interactive**](https://tchatchoualionel30.github.io/dossier-credit-augmente/) · [Présentation en deux pages](docs/guide.pdf) · [Détail des résultats](docs/evaluation.md) · [Essais du modèle](docs/iterations.md)

[![Dossier fictif Atelier Orbe, plan de financement, devis et indice Insee](docs/dossier.png)](https://tchatchoualionel30.github.io/dossier-credit-augmente/)

## Un rendez-vous en 90 secondes

1. **Atelier Orbe.** Ouvrir « Vérifier les pièces ». L’écart de 15 000 € justifie une question sur les postes à financer. Cliquer sur DEM puis sur PIECES pour remonter aux fiches synthétiques.
2. **Assistant IA.** Sélectionner « Délais clients ». Le délai passe de 44 à 62 jours, les ventes progressent de 14 % et la trésorerie diminue de 31 000 €. Les données ne suffisent pas à établir un lien de cause à effet. Choisir une relance puis relire et exporter la note en texte ou en JSON.
3. **Décision.** Le graphe s’abstient avant de solliciter le modèle. La relecture ne lève jamais une anomalie.
4. **Studio Azurine.** Les quatre contrôles passent. Comparer avec Comptoir Liseron, où un devis ancien et un échéancier absent nécessitent une relance.
5. **Évaluation.** Filtrer les erreurs pour examiner les trois mauvais premiers résultats et la question hors périmètre ayant renvoyé un extrait.

La page publique et le fichier [docs/index.html](docs/index.html) fonctionnent sans clé et sans serveur. Ils rejouent les résultats enregistrés d’exécutions réelles. La consultation, la recherche par mots dans les fiches, la sélection de questions, les annotations et les exports fonctionnent dans le navigateur. Les annotations disparaissent au rechargement. **Pour les questions libres et la génération à la demande, utiliser le serveur Python local.**

## D’où viennent les données ?

L’arrêté historique du **31 octobre 2026** associe quatre séries de douze observations mensuelles de l’Insee, deux publications Banque de France et une fiche de lecture des orientations de l’EBA. Les [sept fiches publiques](data/public.json) sont datées et liées aux [publications d’origine](docs/sources.md). L’indice sectoriel décrit une enquête d’opinion. Les moyennes nationales ne préjugent pas du tarif ou de l’issue d’un dossier individuel.

Les sources consultées ne fournissent pas, ensemble, la demande du dirigeant, son devis, ses relevés, les comptes associés et la politique interne d’une banque. Les [quatre entreprises](data/dossiers.json), les chiffres qui leur sont attribués, les pièces résumées et la règle de contrôle R-04 sont fictifs. L’application simule des données déjà extraites, sans import de vrais justificatifs. Aucune affiliation avec une banque.

## Résultats et limites

| Indicateur | Mots seuls | Recherche enrichie |
|---|---:|---:|
| Bonne source en tête | 46 / 60 | 57 / 60 |
| Bonne source parmi les trois premières | 52 / 60 | 60 / 60 |
| Abstention sur les questions hors champ | 8 / 20 | 19 / 20 |

Le test porte sur **80 questions annotées à la main**, construites avec le vocabulaire du corpus. Il mesure le classement des sources sur ce jeu. Le [rapport de recherche](docs/evaluation.md) et les [résultats par question](results/retrieval.json) montrent les limites du classement. Par exemple, la recherche générale renvoie des comptes globaux pour une question sur les ventes à l’étranger. Le graphe ajoute une vérification de périmètre en amont.

Trois versions du contexte et des consignes ont produit **48 relances** avec Qwen2.5 1.5B Instruct Q4 sur CPU. En appliquant les mêmes contrôles aux sorties enregistrées, 6, 7 puis 16 propositions sur 16 passent. La dernière série contient 7 formulations distinctes. Les [essais de prompt](docs/iterations.md) décrivent ce que ce test ne contrôle pas. Une question grammaticalement valide peut être peu utile. Aucun gain de temps en agence n’a été mesuré.

![Comparaison des deux méthodes de recherche et exemple de limite](docs/evaluation.png)

## Exécuter le projet

Python 3.13 x64. Depuis la racine du dépôt extrait, dans un environnement virtuel vide.

```bash
python -m pip install -r requirements.txt
python app.py
```

Ouvrir [127.0.0.1:8765](http://127.0.0.1:8765/). Dans « Assistant IA », le champ libre exécute la recherche Python sans modèle. Les cinq exemples guidés de chaque dossier restent disponibles en relecture.

Pour activer l’inférence, suivre [l’installation du modèle local](docs/modele.md) et garder la même fenêtre. Après téléchargement des poids et configuration de `CREDIT_MODEL_DIR`, lancer `python app.py --llm` à la place de `python app.py`. Essayer « Quel est le montant du prêt demandé ? » puis « Faut-il accepter le crédit ? ». Le premier appel charge le modèle. Arrêter avec Ctrl+C.

### Pipeline Python

```mermaid
flowchart LR
    Q[Question et dossier] --> S[Filtre du périmètre]
    S --> R[Recherche TF-IDF]
    S --> A[Abstention]
    R -->|aucune fiche| A
    R -->|1re fiche| P[Contexte LangChain]
    P --> L[Qwen en local]
    L --> V[Schéma et contrôles]
    V -->|conforme| H[Relecture du conseiller]
    V -->|échec| E[Extrait seul]
    E --> H
    D[Comptes et pièces] --> C[Calculs et alertes Python]
    C --> H
```

- [LangGraph](credit/workflow.py) orchestre les étapes, l’abstention et le retour à l’extrait si la génération échoue. Le moteur scikit-learn combine mots, fragments de mots, synonymes et règles de périmètre. Trois références au maximum sont présentées. La première fournit le contexte de la génération.
- [LangChain Core](prompts/entretien.txt) assemble le prompt. Pydantic vérifie le JSON retourné. Le logiciel affiche la fiche sélectionnée telle quelle et sépare la formulation générée. Le modèle ne recalcule aucun montant.
- [Les contrôles de préparation](credit/engine.py) restent indépendants du modèle. Ils portent sur le rapprochement des montants HT, la date du devis, les relevés et l’échéancier. Voir la [recette métier](docs/recette.md) et le protocole proposé pour une revue avec les équipes métiers et IT.

### Reproduire les vérifications

```bash
python tools/verifier_sources.py
python evaluate.py
python compare_prompts.py
python build.py
python -m pytest -q
```

La commande `python tools/verifier_sources.py --en-ligne` compare le corpus aux pages d’origine. Pour régénérer les résultats du modèle, exécuter `python generate.py` après installation du modèle, puis reconstruire la page avec `python build.py`. Les fichiers de résultat et les durées seront remplacés. Les tests hors ligne vérifient les calculs, les mutations, les classements, les réponses enregistrées, les erreurs, le serveur local et la synchronisation de la page.

## Portée

Les quatre cas sont fournis ensemble au navigateur. Il n’y a pas d’authentification, de gestion d’habilitations, d’audit persistant ou d’intégration au système d’une banque. L’application locale est prévue pour un seul poste de démonstration. Ne saisir aucune donnée réelle. Pour évaluer un pilote, définir avec les utilisateurs les erreurs critiques, un jeu indépendant et le temps de préparation à mesurer avec et sans l’outil.
