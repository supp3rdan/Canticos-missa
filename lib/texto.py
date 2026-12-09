"""Limpeza de letras coladas ou lidas por OCR, e sugestão de título. Sem dependências."""
import re

CARACTERES_INVISIVEIS = re.compile("[​‌‍﻿]")
MARCADOR = re.compile(r"^\s*[•·\-\*]+\s+")
NUMERACAO = re.compile(r"^\s*\d{1,2}[.)]\s+")
ROTULO_DE_PARTE = re.compile(r"^(refr[aã]o|coro|estrofe|ponte|bridge|\d+)\b", re.IGNORECASE)


def limpar_letra(texto: str) -> str:
    t = CARACTERES_INVISIVEIS.sub("", (texto or "").replace("\r\n", "\n").replace("\r", "\n"))
    linhas = []
    for linha in t.split("\n"):
        linha = MARCADOR.sub("", linha)
        linha = NUMERACAO.sub("", linha)
        linhas.append(re.sub(r"[ \t]+", " ", linha).strip())

    saida = []
    ultima_vazia = False
    for linha in linhas:
        if not linha:
            if saida and not ultima_vazia:
                saida.append("")
            ultima_vazia = True
        else:
            saida.append(linha)
            ultima_vazia = False
    return "\n".join(saida).strip()


def sugerir_titulo(texto: str):
    """Primeira linha curta que não seja rótulo de parte (Refrão, Coro, 1...). Pode errar."""
    for linha in (texto or "").splitlines():
        linha = linha.strip()
        if not linha or ROTULO_DE_PARTE.match(linha):
            continue
        if len(linha) <= 60 and not linha.endswith((",", ";")):
            return linha
        return None
    return None
