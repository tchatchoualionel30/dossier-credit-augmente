# Comment améliorer la question proposée au conseiller ?

Le modèle Qwen2.5 1.5B Instruct Q4 a tourné sur le même poste, sans appel externe. Pour chaque version, quatre recherches sont rejouées sur chacune des quatre entreprises. Elles portent sur les justificatifs, les délais de paiement, le chiffre d’affaires et la conjoncture. La cinquième requête, qui demanderait une décision, est arrêtée avant l’inférence. Elle ne figure pas dans le dénominateur.

## Les 48 sorties du modèle

| Version | Contexte fourni | Relances passant les contrôles | Formulations distinctes conservées |
|---|---|---:|---:|
| [Premier essai](../results/essai-1.json) | Question du conseiller, fiche complète, exemple de JSON | 6 / 16 | 4 |
| [Deuxième essai](../results/essai-2.json) | Consigne plus ciblée après la fiche complète et la requête | 7 / 16 | 5 |
| [Version de la démo](../results/generation.json) | Fiche ou extrait ciblé, angle d’entretien et début de question, sans la requête brute | 16 / 16 | 7 |

La commande `python compare_prompts.py` applique **les mêmes contrôles actuels aux trois séries enregistrées**. Les deux premiers fichiers conservent les textes bruts des essais, y compris les erreurs. Ils permettent de vérifier les décomptes, sans reconstituer les anciennes versions du programme. Les trois essais emploient les mêmes requêtes et les mêmes documents. Les identifiants de prompt couvrent le gabarit texte, les empreintes des dossiers couvrent les fiches. Le code de préparation du contexte a lui aussi évolué.

Au premier essai, le modèle recopiait parfois la requête. Au deuxième, il reprenait parfois des dates ou des montants. Pour la troisième version, le graphe utilise la requête pour sélectionner la source puis l’écarte du message transmis au modèle. Pour PIECES, il transmet le constat pertinent issu des contrôles. Les valeurs chiffrées sont masquées dans le contexte génératif hors fiche DEM. L’extrait présenté au conseiller reste intact. Le modèle propose une question, le calcul du prêt et les contrôles documentaires restent dans le code Python.

## Lecture critique

Le filtre contrôle notamment le schéma JSON, l’identifiant de la source, la longueur, l’absence de chiffres arabes, certaines formulations de décision, la répétition exacte de la recherche et la présence du nom complet d’une autre entreprise de l’échantillon. Certaines paraphrases passent. Par exemple, la relance sur les ventes demande comment elles ont évolué alors que les comptes le disent déjà. Un conseiller pourrait préférer demander quel produit explique cette évolution. La même question revient sur plusieurs dossiers.

Les 16 sorties finales satisfont ces tests mécaniques. Leur intérêt en rendez-vous reste à mesurer. Les règles lexicales sont limitées et ne garantissent pas la fidélité sémantique ou la confidentialité. Une [grille de revue](recette.md) décrit le travail à mener avec les utilisateurs. Les questions ayant servi à ajuster le système, le prochain essai devrait employer des cas inédits rédigés par les métiers.

## Rejouer

Le [mode local](modele.md) permet de refaire le dernier essai avec `python generate.py`. Cette commande remplace le fichier de génération, y compris les durées qui dépendent du poste. Exécuter ensuite `python build.py` et les tests. Les sorties peuvent varier suivant le matériel. Revoir les relances et mettre à jour les décomptes avant de diffuser une nouvelle version.
