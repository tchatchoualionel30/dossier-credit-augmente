# Génération locale avec Qwen

La fonction `credit.local.generate(prompt)` compose une demande et renvoie le texte de l’objet JSON produit par le modèle. Le modèle propose une question d’entretien. Les calculs et les contrôles métier restent séparés de la génération. Une question proposée exige une relecture. Le programme ne décide jamais de l’octroi d’un crédit.

L’inférence fonctionne sur CPU sans clé ni abonnement. L’installation initiale nécessite un accès aux paquets Python et aux poids publics. Une fois les deux fichiers vérifiés, le mode direct fonctionne hors ligne. Les poids sont stockés à part du dépôt.

## Préparer le modèle

Exemple PowerShell à exécuter depuis la racine du dépôt avec Python 3.13 x64. Utiliser un environnement virtuel et un dossier de données hors du dépôt. Prévoir au moins 1,8 Go pour les deux fichiers, en plus de l’environnement Python et de la mémoire nécessaire à l’inférence.

```powershell
python -m venv ..\env-credit
$python = (Resolve-Path ..\env-credit\Scripts\python.exe).Path
& $python -m pip install -r requirements.txt
& $python -m pip install onnxruntime==1.22.1 tokenizers==0.21.4
& $python scripts/setup_llm.py --dir ..\modele-credit --download
```

Le [script de préparation](../scripts/setup_llm.py) limite le téléchargement aux deux fichiers nommés ci-dessous. Il compare le nombre d’octets et le SHA-256 avant de finaliser le fichier. En cas d’écart, il s’arrête. Le relancer sans `--download` pour contrôler un dossier déjà préparé. Si un fichier existant est invalide, le conserver à part pour diagnostic puis choisir un nouveau dossier.

## Mode direct, sans serveur

Dans la même fenêtre, exécuter les commandes suivantes. Le premier appel charge le modèle. Les suivants réutilisent le moteur dans le même processus.

```powershell
$env:CREDIT_MODEL_DIR = (Resolve-Path ..\modele-credit).Path
& $python generate.py --essai
```

Le mode direct est prioritaire lorsque `CREDIT_MODEL_DIR` est renseigné. Il évite la liaison HTTP. Pour refaire l’ensemble des parcours et mettre à jour la trace locale, lancer `& $python generate.py` sans l’option d’essai.

## Variante avec serveur sur le même poste

Pour conserver le moteur en mémoire entre plusieurs commandes, ouvrir une première fenêtre PowerShell à la racine du dépôt.

```powershell
& ..\env-credit\Scripts\python.exe scripts/setup_llm.py --dir ..\modele-credit --serve --threads 4
```

Attendre le message de disponibilité avant de lancer ces commandes dans une deuxième fenêtre ouverte au même endroit.

```powershell
$env:CREDIT_MODEL_DIR = $null
Invoke-RestMethod -Uri 'http://127.0.0.1:8392/health'
& ..\env-credit\Scripts\python.exe generate.py --essai
```

Arrêter le serveur avec Ctrl+C dans sa fenêtre. Il écoute uniquement sur la boucle locale IPv4, sans authentification entre les processus du même ordinateur. N’exposer aucun port à un autre poste. Utiliser les dossiers fictifs de cette démonstration.

Le serveur accepte une requête à la fois sur `POST /v1/chat/completions` avec le nom `qwen-local`. Il prend en charge le sous-ensemble du format de conversation employé par [le client Python](../credit/local.py). Il ne prend en charge ni flux continu, ni outils, ni endpoint distant. Le client contacte directement 127.0.0.1, sans proxy ni redirection. Le serveur journalise les volumes et la durée, sans inclure le texte de la demande ou de la réponse.

## Contrôle rapide d’une génération

Le code suivant convient aux deux modes. Dans un interpréteur Python ouvert à la racine du projet, utiliser la même configuration d’environnement que ci-dessus.

```python
import json
from credit.local import generate

texte = generate(
    "La source PIECES constate une différence entre le montant du devis et celui du plan de financement. "
    "Demande au dirigeant d’expliquer la cause de cet écart. Format JSON avec seulement deux clés : "
    "source qui vaut PIECES et question qui contient une question directe en français, commençant par Comment."
)
objet = json.loads(texte)
assert objet["source"] == "PIECES"
assert objet["question"].rstrip().endswith("?")
print(objet)
```

Exemple obtenu en mode direct sur CPU avec le modèle ci-dessous.

```json
{"source": "PIECES", "question": "Comment expliquez-vous l'écart entre le montant du devis et celui du plan de financement?"}
```

Une différence de formulation est possible selon le matériel ou la version du moteur. Le décodage choisit à chaque étape le jeton le plus probable. Il commence par une accolade ouvrante et s’arrête au premier objet JSON complet. Les clés et les valeurs sont générées. La limite d’entrée du démonstrateur est de 4 096 jetons, consigne comprise. Le client demande au maximum 160 jetons de sortie. Un objet incomplet provoque une erreur. La validité du JSON seule ne garantit ni la qualité de la question ni la justesse de la source.

## Provenance et intégrité

Modèle de base [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct). Variante utilisée [ONNX Community, révision d54957e](https://huggingface.co/onnx-community/Qwen2.5-1.5B-Instruct/tree/d54957e3af1be04546436e874a60fe386041b244). L’exécution emploie [ONNX Runtime](https://onnxruntime.ai/docs/get-started/with-python.html) en mode CPU avec quatre fils par défaut et le tokenizer du même instantané. Le moteur conserve les clés et valeurs d’attention pendant chaque requête, puis les abandonne. Les poids ne sont pas inclus dans le projet.

| Fichier | Octets | SHA-256 |
|---|---:|---|
| model_q4.onnx | 1 787 566 590 | `70c24509f760fed9a8f50391165c46a87660197028a42c4547763f1c173ddea6` |
| tokenizer.json | 7 031 673 | `a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf` |

La révision complète est `d54957e3af1be04546436e874a60fe386041b244`. Le téléchargement initial a été rapproché de l’empreinte publique des poids et de l’identifiant Git du tokenizer avant de figer ces deux SHA-256.
