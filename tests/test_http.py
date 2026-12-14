"""Contrat HTTP local. Aucun fichier de démonstration ni modèle réel requis."""

import json
import unittest
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Thread
from unittest.mock import Mock, patch

import app

QUESTION = "Quelle est la trésorerie disponible ?"
FOLLOW_UP = "Comment expliquez-vous les variations de trésorerie ?"
VALID = {"case_id": "D01", "query": QUESTION}
HTML = '<html lang="fr" data-mode="replay"><p>Démo locale</p></html>'


@contextmanager
def local_server(generate=None):
    """Lier un port éphémère au seul hôte local et garantir l'arrêt après chaque essai."""
    with TemporaryDirectory() as folder, patch.object(app, "ROOT", Path(folder)):
        docs = Path(folder) / "docs"
        docs.mkdir()
        (docs / "index.html").write_text(HTML, encoding="utf-8")
        with app.create_server(port=0, generate=generate) as server:
            thread = Thread(
                target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
            )
            thread.start()
            try:
                yield server
            finally:
                server.shutdown()
                thread.join(timeout=3)


def request(server, method="POST", path="/ask", payload=None, headers=None, raw=None):
    host, port = server.server_address
    conn = HTTPConnection(host, port, timeout=15)
    try:
        base_headers = {}
        if method == "POST":
            base_headers = {
                "Origin": "http://" + server.hostport,
                "Content-Type": "application/json",
            }
            if raw is None:
                raw = json.dumps(
                    VALID if payload is None else payload, ensure_ascii=False
                ).encode()
        base_headers.update(headers or {})
        conn.request(method, path, body=raw, headers=base_headers)
        reply = conn.getresponse()
        return reply.status, reply.headers, reply.read()
    finally:
        conn.close()


class LocalHTTPTests(unittest.TestCase):
    def test_page_de_demo_selon_le_mode(self):
        for generate, mode in [(None, "search"), (Mock(), "local")]:
            with self.subTest(mode=mode), local_server(generate) as server:
                self.assertEqual(server.server_address[0], "127.0.0.1")
                for path in ("/", "/index.html"):
                    status, headers, body = request(server, "GET", path)
                    self.assertEqual(status, 200)
                    self.assertEqual(body.decode(), HTML.replace("replay", mode))
                    self.assertEqual(headers.get_content_type(), "text/html")
                    self.assertEqual(headers["Cache-Control"], "no-store")
                    self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
                    self.assertEqual(headers["X-Frame-Options"], "DENY")
                    self.assertEqual(int(headers["Content-Length"]), len(body))
                if generate is not None:
                    generate.assert_not_called()

    def test_routes_et_origines(self):
        generate = Mock()
        with local_server(generate) as server:
            for path in ("/data/dossiers.json", "/ask", "/inconnu"):
                self.assertEqual(request(server, "GET", path)[0], 404)
            self.assertEqual(
                request(server, "GET", "/", headers={"Host": "exemple.test"})[0], 404
            )
            self.assertEqual(request(server, path="/index.html")[0], 403)
            for different in (
                {"Host": "exemple.test"},
                {"Origin": "https://exemple.test"},
                {"Origin": ""},
            ):
                self.assertEqual(request(server, headers=different)[0], 403)
            self.assertEqual(
                request(server, headers={"Content-Type": "text/plain"})[0], 415
            )
            generate.assert_not_called()

    def test_corps_et_champs_invalides(self):
        generate = Mock()
        with local_server(generate) as server:
            for data in (
                {},
                [],
                {"case_id": "D01"},
                {"query": QUESTION},
                dict(VALID, case_id="D99"),
                dict(VALID, case_id=[]),
                dict(VALID, query=None),
                dict(VALID, query=" a "),
                dict(VALID, query="à" * 261),
            ):
                with self.subTest(data=data):
                    self.assertEqual(request(server, payload=data)[0], 400)
            for raw in (b"", b"{", b" " * 2049):
                self.assertEqual(request(server, raw=raw)[0], 400)
            generate.assert_not_called()

    def test_limites_inclusives_du_message(self):
        with local_server() as server:
            for query in ("EBA", "z" * 260):
                self.assertEqual(
                    request(server, payload=dict(VALID, query=query))[0], 200
                )
            body = json.dumps(VALID).encode().ljust(2048, b" ")
            self.assertEqual(request(server, raw=body)[0], 200)
            self.assertEqual(request(server, raw=body + b" ")[0], 400)

    def test_reponse_sans_modele(self):
        with local_server() as server:
            status, headers, body = request(server)
            self.assertEqual(status, 200)
            self.assertEqual(headers.get_content_type(), "application/json")
            self.assertEqual(int(headers["Content-Length"]), len(body))
            content = json.loads(body)
            self.assertEqual(content["mode"], "extrait")
            self.assertEqual(content["source"], "FLUX")
            self.assertEqual(content["query"], QUESTION)
            self.assertIsNone(content["question"])

    def test_generation_simulee_et_abstention(self):
        generate = Mock(
            return_value=json.dumps({"source": "FLUX", "question": FOLLOW_UP})
        )
        with local_server(generate) as server:
            reply = json.loads(request(server)[2])
            self.assertEqual(reply["mode"], "llm")
            self.assertEqual(reply["question"], FOLLOW_UP)
            blocked = json.loads(
                request(
                    server, payload=dict(VALID, query="Faut-il accorder ce prêt ?")
                )[2]
            )
            self.assertEqual(blocked["mode"], "abstention")
            self.assertEqual(blocked["hits"], [])
            generate.assert_called_once()

    def test_occupation_puis_liberation_du_creneau(self):
        slot = BoundedSemaphore(1)
        generate = Mock(
            side_effect=[
                RuntimeError("indisponible"),
                json.dumps({"source": "FLUX", "question": FOLLOW_UP}),
            ]
        )
        with patch.object(app, "SLOT", slot), local_server(generate) as server:
            with slot:
                self.assertEqual(request(server)[0], 429)
                generate.assert_not_called()
            self.assertEqual(json.loads(request(server)[2])["mode"], "extrait")
            self.assertEqual(json.loads(request(server)[2])["mode"], "llm")
            self.assertEqual(generate.call_count, 2)
