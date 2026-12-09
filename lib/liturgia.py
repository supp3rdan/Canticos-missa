"""Ordem da celebração católica e classificação por palavras-chave (sem LLM)."""
import re
import unicodedata

PARTES = [
    ("entrada", "Entrada"),
    ("perdao", "Perdão"),
    ("gloria", "Glória"),
    ("aclamacao", "Aclamação"),
    ("ofertorio", "Ofertório"),
    ("santo", "Santo"),
    ("cordeiro", "Cordeiro de Deus"),
    ("comunhao", "Comunhão"),
    ("pos_comunhao", "Pós-comunhão"),
    ("final", "Final"),
]
PARTE_IDS = [p for p, _ in PARTES]
SEM_PARTE = "sem_parte"
ROTULOS = dict(PARTES)
ROTULOS[SEM_PARTE] = "Para revisar"

# Palavras-chave sem acento e em minúsculas (ver normalizar). Usadas só enquanto
# o modelo de ML ainda não tem exemplos suficientes ou tem pouca confiança.
PALAVRAS_CHAVE = {
    "entrada": ["vinde", "reunidos", "cantemos", "povo de deus"],
    "perdao": ["senhor tende piedade", "piedade", "perdoai", "misericordia"],
    "gloria": ["gloria a deus", "gloria nas alturas", "paz na terra"],
    "aclamacao": ["aleluia", "palavra do senhor"],
    "ofertorio": ["ofertorio", "oferecemos", "oferenda", "pao e vinho", "apresentamos"],
    "santo": ["santo santo santo", "santo e o senhor", "hosana", "bendito o que vem"],
    "cordeiro": ["cordeiro de deus", "tirais o pecado"],
    "comunhao": ["comunhao", "comungar", "corpo de cristo", "pao da vida", "sangue de cristo"],
    "pos_comunhao": ["pos comunhao", "depois de comungar", "enviados", "missao"],
    "final": ["ide em paz", "salve rainha", "bencao final"],
}


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento e sem pontuação. Mesmo pré-processamento do treino."""
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


def classificar_por_palavras(letra: str):
    """Retorna a parte com mais palavras-chave encontradas, ou None."""
    texto = f" {normalizar(letra)} "
    melhor, melhor_score = None, 0
    for parte in PARTE_IDS:
        score = sum(texto.count(f" {kw} ") for kw in PALAVRAS_CHAVE[parte])
        if score > melhor_score:
            melhor, melhor_score = parte, score
    return melhor


def ordem_de(parte: str) -> int:
    return PARTE_IDS.index(parte) if parte in PARTE_IDS else len(PARTE_IDS)


def ordenar(musicas: list) -> list:
    """Ordena pela sequência da celebração; sem parte vai para o fim (estável)."""
    return sorted(musicas, key=lambda m: ordem_de(m.get("parte", SEM_PARTE)))
