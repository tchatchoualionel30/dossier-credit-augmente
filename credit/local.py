"""Client sans dépendance du modèle local de démonstration."""
from http.client import HTTPConnection, HTTPException
from functools import lru_cache
import json
import os
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8392
MODEL = "qwen-local"


@lru_cache(maxsize=1)
def _engine(directory):
    """Option monoprocessus pour les postes sans socket locale."""
    from scripts.setup_llm import Qwen, prepare
    folder = Path(directory)
    prepare(folder, download=False)
    return Qwen(folder, threads=4)


def generate(prompt: str) -> str:
    """Retourne l'objet JSON produit par le modèle, sans simuler de réponse."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Le prompt doit être une chaîne non vide.")
    request = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": (
                "Tu assistes un analyste francophone. Suis exactement le schéma demandé. "
                "Produis uniquement un objet JSON valide en français. Aucune introduction. "
                "Ne prends aucune décision de crédit. N'invente aucun chiffre ni aucune référence."
            )},
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
        "max_tokens": 160,
        "stream": False,
    }
    folder = os.environ.get("CREDIT_MODEL_DIR")
    if folder:
        content, _, _ = _engine(folder).complete(request["messages"], request["max_tokens"])
        return content
    conn = HTTPConnection(HOST, PORT, timeout=180)
    try:
        conn.request("POST", "/v1/chat/completions",
                     body=json.dumps(request, ensure_ascii=False).encode("utf-8"),
                     headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read(256 * 1024)
        if response.status != 200:
            raise RuntimeError(f"Génération locale refusée (HTTP {response.status}).")
        choice = json.loads(raw)["choices"][0]
        if choice["finish_reason"] != "stop":
            raise ValueError("La génération est incomplète.")
        content = choice["message"]["content"]
        if not isinstance(content, str) or not isinstance(json.loads(content), dict):
            raise ValueError("Un objet JSON du modèle est requis.")
        return content
    except (OSError, HTTPException) as exc:
        raise RuntimeError("Modèle local indisponible sur 127.0.0.1:8392. Voir docs/modele.md.") from exc
    finally:
        conn.close()
