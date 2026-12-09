import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SUPABASE_URL", "https://exemplo.invalid")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "teste")

from fastapi.testclient import TestClient  # noqa: E402

from api.index import app  # noqa: E402


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json(), {"ok": True})

    def test_partes_na_ordem_da_celebracao(self):
        ids = [p["id"] for p in self.client.get("/api/partes").json()]
        self.assertEqual(ids[0], "entrada")
        self.assertEqual(ids[-1], "final")
        self.assertEqual(len(ids), 10)

    def test_sugerir_parte_sem_modelo_usa_palavras(self):
        r = self.client.post("/api/sugerir-parte", json={"letra": "Aleluia, aleluia"})
        self.assertEqual(r.json()["parte"], "aclamacao")

    def test_criar_folha_sem_musicas_e_recusado(self):
        r = self.client.post("/api/folhas", json={"musicas": []})
        self.assertEqual(r.status_code, 422)

    def test_parte_fora_da_lista_e_recusada_antes_de_tocar_no_banco(self):
        r = self.client.post("/api/folhas", json={
            "musicas": [{"titulo": "X", "letra": "y", "parte": "inventada"}],
        })
        self.assertEqual(r.status_code, 422)

    def test_analisar_com_texto_vazio_e_recusado_antes_do_banco(self):
        r = self.client.post("/api/letra/analisar", json={"letra": "   \n  "})
        self.assertEqual(r.status_code, 422)

    def test_ocr_recusa_tipo_que_nao_e_imagem(self):
        r = self.client.post("/api/ocr", files={"arquivo": ("x.txt", b"abc", "text/plain")})
        self.assertEqual(r.status_code, 415)

    def test_ocr_sem_servico_configurado_responde_503(self):
        os.environ.pop("OCR_URL", None)
        r = self.client.post("/api/ocr", files={"arquivo": ("x.png", b"\x89PNG", "image/png")})
        self.assertEqual(r.status_code, 503)
        self.assertIn("OCR_URL", r.json()["detail"])

    def test_raiz_entrega_a_pagina(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Folha de cantos", r.text)
        self.assertIn("text/html", r.headers["content-type"])

    def test_js_e_css_sao_entregues(self):
        self.assertEqual(self.client.get("/app.js").status_code, 200)
        self.assertEqual(self.client.get("/style.css").status_code, 200)


if __name__ == "__main__":
    unittest.main()
