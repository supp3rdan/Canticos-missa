"""Divide a letra em estrofes e marca o refrão, para a folha impressa. Sem dependências.

A letra original não muda: esta análise só decide como imprimir cada estrofe.
Ordem das pistas de refrão (da mais forte para a mais fraca):
1. marcação explícita ("Refrão", "Refrão:", "R:", "Coro");
2. estrofe repetida igual na mesma música;
3. estrofe sem número quando as outras estrofes são numeradas ("1.", "2)").
Repetições do refrão viram uma linha "(Refrão)", para economizar papel.
"""
import re

SO_MARCA = re.compile(r"^\s*(refr[aã]o|coro|r)\s*[:.\-–]?\s*$", re.IGNORECASE)
NUMERADA = re.compile(r"^\s*\d{1,2}[.)]\s+")
# Linha só com indicação de repetição: "(bis)", "bis", "2x", "(3 vezes)".
SO_REPETICAO = re.compile(r"^\s*\(?\s*(bis|\d+\s*x|\d+\s*vezes)\s*\)?\s*[.!]?\s*$", re.IGNORECASE)
LINHA_REPETE_REFRAO = "(Refrão)"


def _blocos(letra: str) -> list:
    texto = (letra or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    blocos, atual = [], []
    for linha in texto.split("\n"):
        linha = linha.rstrip()
        if linha.strip():
            atual.append(linha.strip())
        elif atual:
            blocos.append(atual)
            atual = []
    if atual:
        blocos.append(atual)
    return blocos


def _tirar_marca(linhas: list):
    """Retorna (linhas_sem_marca, tinha_marca)."""
    primeira = linhas[0]
    if SO_MARCA.match(primeira):
        return linhas[1:], True
    # "Refrão texto", "Refrão: texto", "Coro: texto" ou "R: texto". "Coro" e "R" só contam
    # com pontuação, para não pegar "Coro de anjos" nem palavras com R.
    m = re.match(r"^\s*refr[aã]o\s*[:.\-–]?\s+|^\s*(coro|r)\s*[:.\-–]\s*", primeira, re.IGNORECASE)
    if m:
        resto = primeira[m.end():].strip()
        return ([resto] if resto else []) + linhas[1:], True
    return linhas, False


def _chave(linhas: list) -> str:
    return "\n".join(re.sub(r"\s+", " ", l).strip().lower() for l in linhas)


def analisar(letra: str) -> list:
    """Lista de estrofes: {"linhas": [...], "refrao": bool, "repeticao": bool}.

    Uma estrofe com repeticao=True é uma volta do refrão: imprima só "(Refrão)".
    """
    estrofes = []
    marca_pendente = False  # "Refrão:" sozinho num bloco vale para o bloco seguinte
    for bloco in _blocos(letra):
        linhas, marcada = _tirar_marca(bloco)
        if not linhas:
            marca_pendente = marca_pendente or marcada
            continue
        estrofes.append({"linhas": linhas, "refrao": marcada or marca_pendente, "repeticao": False})
        marca_pendente = False

    def candidata(e):  # pode ser refrão por inferência
        primeira = e["linhas"][0]
        return not NUMERADA.match(primeira) and not all(SO_REPETICAO.match(l) for l in e["linhas"])

    contagem = {}
    for e in estrofes:
        k = _chave(e["linhas"])
        contagem[k] = contagem.get(k, 0) + 1

    numeradas = sum(1 for e in estrofes if NUMERADA.match(e["linhas"][0]))
    ha_marcada = any(e["refrao"] for e in estrofes)
    marcadas = {_chave(e["linhas"]) for e in estrofes if e["refrao"]}
    for e in estrofes:
        k = _chave(e["linhas"])
        if e["refrao"] or not candidata(e):
            continue
        if ha_marcada:
            e["refrao"] = k in marcadas  # volta de um refrão marcado
        elif contagem[k] > 1:
            e["refrao"] = True
        elif numeradas >= 2 and len(estrofes) > numeradas:
            e["refrao"] = True

    vistas = set()
    for e in estrofes:
        if not e["refrao"]:
            continue
        k = _chave(e["linhas"])
        if k in vistas:
            e["repeticao"] = True
        vistas.add(k)
    return estrofes
