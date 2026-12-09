"""API FastAPI (Vercel). Todas as rotas ficam em /api. Nada de segredo sai daqui."""
import sys
from datetime import date
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402
from fastapi import FastAPI, File, Request, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, Response  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from lib import liturgia, ocr_cliente, servico  # noqa: E402
from lib.classificador import decidir_parte, modelo_padrao  # noqa: E402
from lib.supa import Supabase  # noqa: E402

app = FastAPI(title="Folha de cantos")
RAIZ = Path(__file__).resolve().parent.parent

# A Vercel manda todas as requisições para esta função, então a página e o JS/CSS
# também são entregues aqui (senão a raiz responde 404).
FRONT = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"), "/app.js": ("app.js", "text/javascript")}


def _arquivo_front(nome, media):
    return FileResponse(RAIZ / nome, media_type=media)


@app.get("/", include_in_schema=False)
def pagina():
    return _arquivo_front(*FRONT["/"])


@app.get("/style.css", include_in_schema=False)
def estilo():
    return _arquivo_front(*FRONT["/style.css"])


@app.get("/app.js", include_in_schema=False)
def script():
    return _arquivo_front(*FRONT["/app.js"])


class MusicaIn(BaseModel):
    titulo: str = Field(min_length=1, max_length=120)
    letra: str = Field(min_length=1, max_length=8000)
    parte: Optional[str] = None


class FolhaIn(BaseModel):
    igreja: Optional[str] = Field(None, max_length=120)
    data: Optional[date] = None
    tema: Optional[str] = Field(None, max_length=120)
    musicas: List[MusicaIn] = Field(min_length=1, max_length=40)


class CorrecaoIn(BaseModel):
    indice: int = Field(ge=0)
    parte: str = Field(max_length=20)


class CorrecoesIn(BaseModel):
    correcoes: List[CorrecaoIn] = Field(min_length=1, max_length=40)


class LetraIn(BaseModel):
    letra: str = Field(min_length=1, max_length=8000)


@app.exception_handler(LookupError)
async def _nao_encontrado(request: Request, exc: LookupError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def _entrada_invalida(request: Request, exc: ValueError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(KeyError)
async def _configuracao(request: Request, exc: KeyError):
    return JSONResponse(status_code=500, content={"detail": f"Configuração ausente: {exc}"})


@app.exception_handler(httpx.HTTPError)
async def _banco_fora(request: Request, exc: httpx.HTTPError):
    return JSONResponse(status_code=502, content={"detail": "Falha ao falar com o banco de dados"})


@app.exception_handler(RuntimeError)
async def _servico_indisponivel(request: Request, exc: RuntimeError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/partes")
def partes():
    return [{"id": p, "rotulo": r} for p, r in liturgia.PARTES]


@app.post("/api/sugerir-parte")
def sugerir_parte(entrada: LetraIn):
    parte, origem, confianca = decidir_parte(entrada.letra, modelo_padrao())
    return {"parte": parte, "rotulo": liturgia.ROTULOS[parte], "origem": origem, "confianca": confianca}


@app.post("/api/folhas", status_code=201)
def criar(entrada: FolhaIn):
    return servico.criar_folha(
        Supabase(), entrada.igreja, entrada.data, entrada.tema,
        [m.model_dump() for m in entrada.musicas],
    )


@app.get("/api/folhas")
def listar():
    return servico.listar(Supabase())


@app.get("/api/folhas/{folha_id}")
def obter(folha_id: str):
    return servico.obter(Supabase(), folha_id)


@app.post("/api/folhas/{folha_id}/slides")
def slides(folha_id: str):
    return servico.gerar_slides(Supabase(), folha_id)


@app.get("/api/folhas/{folha_id}/arquivo/{tipo}")
def arquivo(folha_id: str, tipo: str):
    if tipo not in servico.TIPOS:
        return JSONResponse(status_code=404, content={"detail": "Tipo inválido"})
    dados, media = servico.baixar(Supabase(), folha_id, tipo)
    return Response(
        content=dados,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="folha-{folha_id}.{tipo}"'},
    )


@app.post("/api/folhas/{folha_id}/partes")
def corrigir(folha_id: str, entrada: CorrecoesIn):
    return servico.corrigir_partes(Supabase(), folha_id, [c.model_dump() for c in entrada.correcoes])


@app.post("/api/letra/analisar")
def analisar(entrada: LetraIn):
    return servico.analisar_letra(Supabase(), entrada.letra)


OCR_TIPOS = {"image/jpeg", "image/png", "image/webp"}
OCR_MAX_BYTES = 4 * 1024 * 1024


@app.post("/api/ocr")
async def ocr(arquivo: UploadFile = File(...)):
    if arquivo.content_type not in OCR_TIPOS:
        return JSONResponse(status_code=415, content={"detail": "Envie uma imagem JPEG, PNG ou WebP"})
    dados = await arquivo.read()
    if len(dados) > OCR_MAX_BYTES:
        return JSONResponse(status_code=413, content={"detail": "Imagem maior que 4 MB"})
    linhas_lidas = ocr_cliente.extrair_linhas(dados, arquivo.content_type)
    return servico.analisar_letra(Supabase(), "\n".join(linhas_lidas))
