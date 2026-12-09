"""Divide a letra em blocos de até N linhas, para slides lidos de longe."""
import re

MAX_LINHAS = 4


def dividir_slides(letra: str, max_linhas: int = MAX_LINHAS) -> list:
    texto = (letra or "").replace("\r\n", "\n").strip()
    estrofes = [e for e in re.split(r"\n\s*\n", texto) if e.strip()]
    slides = []
    for estrofe in estrofes:
        linhas = [l.strip() for l in estrofe.splitlines() if l.strip()]
        for i in range(0, len(linhas), max_linhas):
            slides.append(linhas[i:i + max_linhas])
    return slides
