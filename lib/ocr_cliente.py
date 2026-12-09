"""Cliente do serviço OCR (ocr/app.py), que roda fora da Vercel por causa do tamanho.

Configuração: OCR_URL (base do serviço) e OCR_TOKEN (mesmo valor do serviço).
"""
import os

import httpx

TIMEOUT = 60


def extrair_linhas(dados: bytes, tipo: str, nome: str = "imagem") -> list:
    url = os.environ.get("OCR_URL", "").rstrip("/")
    if not url:
        raise RuntimeError("OCR não configurado: defina OCR_URL no servidor")
    cabecalhos = {}
    token = os.environ.get("OCR_TOKEN", "")
    if token:
        cabecalhos["X-Chave-OCR"] = token
    r = httpx.post(
        f"{url}/ocr",
        files={"arquivo": (nome, dados, tipo)},
        headers=cabecalhos,
        timeout=TIMEOUT,
    )
    if r.status_code == 401:
        raise RuntimeError("OCR recusou a chave: confira OCR_TOKEN")
    r.raise_for_status()
    return r.json()["linhas"]
