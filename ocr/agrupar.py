"""Junta as caixas do OCR em linhas de texto, de cima para baixo e da esquerda para a direita.

Sem dependências: recebe as caixas no formato do RapidOCR (4 pontos por caixa).
"""


def _propriedades(caixa):
    xs = [p[0] for p in caixa]
    ys = [p[1] for p in caixa]
    return min(xs), (min(ys) + max(ys)) / 2, max(ys) - min(ys)


def linhas(caixas, textos):
    caixas = [] if caixas is None else caixas
    textos = [] if textos is None else textos
    itens = []
    for caixa, texto in zip(caixas, textos):
        texto = (texto or "").strip()
        if not texto:
            continue
        x, yc, altura = _propriedades(caixa)
        itens.append({"x": float(x), "yc": float(yc), "h": max(float(altura), 1.0), "t": texto})
    itens.sort(key=lambda i: i["yc"])

    grupos = []
    for item in itens:
        if grupos:
            linha = grupos[-1]
            # mesma linha quando o centro vertical está a menos de metade da altura da caixa
            if abs(item["yc"] - linha["yc"]) < 0.5 * linha["h"]:
                linha["itens"].append(item)
                continue
        grupos.append({"yc": item["yc"], "h": item["h"], "itens": [item]})

    saida = []
    for grupo in grupos:
        partes = sorted(grupo["itens"], key=lambda i: i["x"])
        saida.append(" ".join(p["t"] for p in partes))
    return saida
