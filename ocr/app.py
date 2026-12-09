"""Serviço de OCR (RapidOCR/ONNX). Roda em contêiner separado, fora da Vercel.

Rota única: POST /ocr com um arquivo de imagem. Devolve as linhas reconhecidas.
Se OCR_TOKEN estiver definido, exige o cabeçalho X-Chave-OCR com o mesmo valor.
"""
import hmac
import io
import os
from functools import lru_cache

import numpy as np
from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from PIL import Image
from rapidocr import RapidOCR

from agrupar import linhas

MAX_BYTES = 4 * 1024 * 1024
TIPOS = {"image/jpeg", "image/png", "image/webp"}

app = FastAPI(title="OCR de letras")


@lru_cache(maxsize=1)
def motor():
    return RapidOCR()


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/ocr")
async def ocr(
    arquivo: UploadFile = File(...),
    x_chave_ocr: str | None = Header(default=None),
):
    esperado = os.environ.get("OCR_TOKEN", "")
    if esperado and not hmac.compare_digest(x_chave_ocr or "", esperado):
        raise HTTPException(status_code=401, detail="Chave inválida")
    if arquivo.content_type not in TIPOS:
        raise HTTPException(status_code=415, detail="Envie uma imagem JPEG, PNG ou WebP")
    dados = await arquivo.read()
    if len(dados) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Imagem maior que 4 MB")
    try:
        img = Image.open(io.BytesIO(dados)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=422, detail="Não consegui abrir a imagem")
    resultado = motor()(np.array(img))
    if resultado.boxes is None:
        return {"linhas": []}
    return {"linhas": linhas(resultado.boxes, resultado.txts)}
