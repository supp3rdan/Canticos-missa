"""Modelo de ML (TF-IDF + regressão logística) em formato JSON, previsão em Python puro.

O treino acontece offline (scripts/treinar_modelo.py, com scikit-learn). Aqui só
se lê os pesos, para caber no limite de tamanho das funções da Vercel.
"""
import json
import math
import re
from functools import lru_cache
from pathlib import Path

from .liturgia import SEM_PARTE, classificar_por_palavras, normalizar

TOKEN = re.compile(r"(?u)\b\w\w+\b")  # mesmo padrão do TfidfVectorizer padrão
LIMIAR_CONFIANCA = 0.6
MODELO_PADRAO = Path(__file__).resolve().parent.parent / "model" / "modelo_partes.json"


class ModeloPartes:
    def __init__(self, dados: dict):
        self.vocab = dados["vocab"]
        self.idf = dados["idf"]
        self.classes = dados["classes"]
        self.coef = dados["coef"]
        self.intercept = dados["intercept"]

    @classmethod
    def carregar(cls, caminho=MODELO_PADRAO):
        p = Path(caminho)
        if not p.exists():
            return None
        return cls(json.loads(p.read_text(encoding="utf-8")))

    def prever(self, letra: str):
        contagem = {}
        for token in TOKEN.findall(normalizar(letra)):
            i = self.vocab.get(token)
            if i is not None:
                contagem[i] = contagem.get(i, 0) + 1
        if not contagem:
            return None, 0.0
        vetor = {i: c * self.idf[i] for i, c in contagem.items()}
        norma = math.sqrt(sum(v * v for v in vetor.values())) or 1.0
        logits = [
            self.intercept[k] + sum(self.coef[k][i] * v for i, v in vetor.items()) / norma
            for k in range(len(self.classes))
        ]
        m = max(logits)
        exps = [math.exp(z - m) for z in logits]
        soma = sum(exps)
        probs = [e / soma for e in exps]
        j = max(range(len(probs)), key=probs.__getitem__)
        return self.classes[j], probs[j]


@lru_cache(maxsize=1)
def modelo_padrao():
    return ModeloPartes.carregar()


def decidir_parte(letra: str, modelo=None):
    """Retorna (parte, origem, confianca). Origem: 'modelo', 'palavras-chave' ou 'nenhuma'."""
    if modelo is not None:
        parte, conf = modelo.prever(letra)
        if parte and conf >= LIMIAR_CONFIANCA:
            return parte, "modelo", round(conf, 2)
    parte = classificar_por_palavras(letra)
    if parte:
        return parte, "palavras-chave", None
    return SEM_PARTE, "nenhuma", None
