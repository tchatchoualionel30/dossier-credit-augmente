"""Préparer ou servir Qwen2.5 1.5B Instruct Q4 en local, sans compte ni clé."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen

REVISION = "d54957e3af1be04546436e874a60fe386041b244"
BASE = f"https://huggingface.co/onnx-community/Qwen2.5-1.5B-Instruct/resolve/{REVISION}/"
FILES = {
    "model_q4.onnx": ("onnx/model_q4.onnx", 1787566590,
                      "70c24509f760fed9a8f50391165c46a87660197028a42c4547763f1c173ddea6"),
    "tokenizer.json": ("tokenizer.json", 7031673,
                       "a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf"),
}
ADDRESS = ("127.0.0.1", 8392)
MODEL = "qwen-local"


def check(path):
    name = path.name.removesuffix(".part")
    _, size, expected = FILES[name]
    if path.stat().st_size != size:
        raise ValueError(f"Taille incorrecte pour {name}.")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(4 * 1024 * 1024):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Empreinte SHA-256 incorrecte pour {name}.")
    print(f"{name}  SHA-256 {expected}", flush=True)


def prepare(folder, download):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (source, size, _) in FILES.items():
        path = folder / name
        if not path.exists():
            if not download:
                raise FileNotFoundError(f"{name} absent. Exécuter d'abord avec --download.")
            pending = folder / (name + ".part")
            print(f"Téléchargement de {name} ({size:,} octets).", flush=True)
            count = 0
            with urlopen(BASE + source, timeout=180) as src, pending.open("wb") as target:
                if not src.geturl().startswith("https://"):
                    raise ValueError("Téléchargement hors HTTPS refusé.")
                while chunk := src.read(4 * 1024 * 1024):
                    count += len(chunk)
                    if count > size:
                        raise ValueError("Taille de téléchargement dépassée.")
                    target.write(chunk)
            check(pending)
            pending.replace(path)
        else:
            check(path)


class Qwen:
    def __init__(self, path, threads):
        import numpy as np
        import onnxruntime as rt
        from tokenizers import Tokenizer
        self.np = np
        options = rt.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session = rt.InferenceSession(str(path / "model_q4.onnx"), options,
                                           providers=["CPUExecutionProvider"])
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.end = {self.tokenizer.token_to_id(t) for t in ("<|im_end|>", "<|endoftext|>")}
        self.inputs = [item.name for item in self.session.get_inputs()[3:]]
        self.outputs = [item.name for item in self.session.get_outputs()[1:]]
        if [x.replace("past_key_values.", "present.") for x in self.inputs] != self.outputs:
            raise ValueError("Le modèle ne présente pas les caches attendus.")
        print(f"ONNX Runtime {rt.__version__}, CPU, {threads} fils.", flush=True)

    def complete(self, messages, limit):
        np = self.np
        if [m["role"] for m in messages] not in (["user"], ["system", "user"]):
            raise ValueError("Un message utilisateur et une instruction système facultative sont attendus.")
        if any(not isinstance(m["content"], str) or "<|" in m["content"] for m in messages):
            raise ValueError("Contenu de message invalide.")
        prompt = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)
        # Amorce syntaxique uniquement. Les clés et toutes les valeurs sont générées.
        prompt += "<|im_start|>assistant\n{"
        tokens = self.tokenizer.encode(prompt, add_special_tokens=False).ids
        if len(tokens) > 4096 or not 1 <= limit <= 256:
            raise ValueError("Limites de la démonstration dépassées.")
        kv = [np.zeros((1, 2, 0, 128), dtype=np.float32) for _ in self.inputs]
        past = 0
        generated = []

        def step(ids):
            nonlocal kv, past
            end = past + len(ids)
            inputs = {
                "input_ids": np.asarray([ids], dtype=np.int64),
                "position_ids": np.arange(past, end, dtype=np.int64)[None, :],
                "attention_mask": np.ones((1, end), dtype=np.int64),
                **dict(zip(self.inputs, kv)),
            }
            logits, *kv = self.session.run(None, inputs)
            past = end
            return int(logits[0, -1].argmax())

        # Limite la mémoire des logits sur les longues pièces.
        for start in range(0, len(tokens), 128):
            token = step(tokens[start:start + 128])
        for _ in range(limit):
            if token in self.end:
                break
            generated.append(token)
            answer = "{" + self.tokenizer.decode(generated, skip_special_tokens=False)
            if "}" in answer:
                try:
                    value, end = json.JSONDecoder().raw_decode(answer)
                    if isinstance(value, dict):
                        return answer[:end], len(tokens), len(generated)
                except json.JSONDecodeError:
                    pass
            token = step([token])
        raise ValueError("Le modèle n'a pas terminé un objet JSON valide.")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Aucun prompt, document ou texte de réponse dans les journaux.
        return

    def send_json(self, status, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"status": "ok", "model": MODEL, "revision": REVISION})
        else:
            self.send_json(404, {"error": "Route inconnue."})

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.send_json(404, {"error": "Route inconnue."})
        if (self.headers.get("Origin") or self.headers.get("Host") not in
                ("127.0.0.1:8392", "localhost:8392") or
                self.headers.get_content_type() != "application/json"):
            return self.send_json(403, {"error": "Client local JSON attendu."})
        start = time.perf_counter()
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 100_000:
                raise ValueError
            args = json.loads(self.rfile.read(size))
            if args["model"] != MODEL or args.get("stream") or args.get("temperature", 0) != 0:
                raise ValueError
            reply, prompt_tokens, completion_tokens = self.server.model.complete(
                args["messages"], int(args.get("max_tokens", 160)))
        except (ValueError, KeyError, TypeError, UnicodeError):
            return self.send_json(422, {"error": "Entrée invalide ou objet JSON incomplet."})
        except Exception as exc:
            print(f"Erreur moteur : {type(exc).__name__}", file=sys.stderr, flush=True)
            return self.send_json(500, {"error": "Échec de l'inférence locale."})
        print(f"{prompt_tokens} jetons en entrée, {completion_tokens} en sortie, "
              f"{time.perf_counter()-start:.2f} s", flush=True)
        self.send_json(200, {
            "object": "chat.completion", "model": MODEL,
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": reply}}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                      "total_tokens": prompt_tokens + completion_tokens},
        })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True, help="Dossier local des poids hors du dépôt")
    parser.add_argument("--download", action="store_true", help="Télécharger les fichiers publics manquants")
    parser.add_argument("--serve", action="store_true", help="Démarrer le service local après contrôle")
    parser.add_argument("--threads", type=int, default=4, choices=range(1, 17))
    args = parser.parse_args()
    prepare(args.dir, args.download)
    if args.serve:
        with HTTPServer(ADDRESS, Handler) as server:
            server.model = Qwen(args.dir, args.threads)
            print("Prêt sur http://127.0.0.1:8392/health. Arrêt par Ctrl+C.", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
