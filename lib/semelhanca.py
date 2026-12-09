"""Encontra músicas já salvas parecidas com o texto colado ou lido por OCR.

Compara título (sequência de caracteres) e palavras da letra (Jaccard). Sem ML e sem internet:
só reconhece o que já está salvo no sistema.
"""
import re
from difflib import SequenceMatcher

from .liturgia import normalizar

LIMITE_TITULO = 0.8
LIMITE_LETRA = 0.5
PALAVRA = re.compile(r"[a-z0-9]{3,}")


def _palavras(texto):
    return set(PALAVRA.findall(normalizar(texto)))


def _jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def parecidas(texto: str, musicas: list, limite: int = 3) -> list:
    palavras_alvo = _palavras(texto)
    titulo_alvo = normalizar(texto.splitlines()[0] if texto.strip() else "")
    melhores = {}
    for m in musicas:
        titulo = m.get("titulo", "")
        score_titulo = SequenceMatcher(None, titulo_alvo, normalizar(titulo)).ratio() if titulo_alvo else 0.0
        score_letra = _jaccard(palavras_alvo, _palavras(m.get("letra", "")))
        if score_titulo < LIMITE_TITULO and score_letra < LIMITE_LETRA:
            continue
        score = max(score_titulo, score_letra)
        chave = normalizar(titulo)
        if chave not in melhores or melhores[chave]["score"] < score:
            melhores[chave] = {
                "titulo": titulo,
                "letra": m.get("letra", ""),
                "parte": m.get("parte"),
                "score": round(score, 2),
            }
    return sorted(melhores.values(), key=lambda r: r["score"], reverse=True)[:limite]
