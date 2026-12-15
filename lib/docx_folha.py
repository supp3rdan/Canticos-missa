"""Folha de cantos em .docx, na ordem da celebração, no formato de folheto.

Cabeçalho em uma coluna (tema, data por extenso, igreja) e corpo em duas colunas,
A4 com margens estreitas: título da parte em maiúsculas com linha embaixo (uma vez
por parte), cantos numerados "1) Título" e refrão em negrito.
"""
from datetime import date
from io import BytesIO

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from .estrofes import LINHA_REPETE_REFRAO, analisar
from .liturgia import ROTULOS

FONTE = "Arial"
MARGEM = Cm(1.27)
ESPACO_COLUNAS_TWIPS = 340  # ~0,6 cm entre as colunas
ESTROFE_CURTA = 10  # estrofes até este número de linhas não se partem entre colunas
MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]


def data_por_extenso(d: date) -> str:
    return f"{d.day:02d} de {MESES[d.month - 1]} de {d.year}"


def _formatar_pagina(secao):
    secao.page_width, secao.page_height = Cm(21), Cm(29.7)
    secao.left_margin = secao.right_margin = MARGEM
    secao.top_margin = secao.bottom_margin = MARGEM


def _colunas(secao, quantidade):
    sect_pr = secao._sectPr
    cols = sect_pr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sect_pr.append(cols)
    cols.set(qn("w:num"), str(quantidade))
    cols.set(qn("w:space"), str(ESPACO_COLUNAS_TWIPS))


def _linha_embaixo(paragrafo, espessura=8):
    p_pr = paragrafo._p.get_or_add_pPr()
    bordas = OxmlElement("w:pBdr")
    baixo = OxmlElement("w:bottom")
    baixo.set(qn("w:val"), "single")
    baixo.set(qn("w:sz"), str(espessura))  # oitavos de ponto
    baixo.set(qn("w:space"), "1")
    baixo.set(qn("w:color"), "000000")
    bordas.append(baixo)
    # A ordem dos filhos de w:pPr é fixa no OOXML: w:pBdr vem antes destes.
    p_pr.insert_element_before(
        bordas, "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
        "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi",
        "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing",
        "w:mirrorIndents", "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
        "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
        "w:pPrChange",
    )


def _paragrafo(doc, depois=0, antes=0, alinhamento=None):
    p = doc.add_paragraph()
    f = p.paragraph_format
    f.space_before, f.space_after, f.line_spacing = Pt(antes), Pt(depois), 1.0
    if alinhamento is not None:
        p.alignment = alinhamento
    return p


def _texto(p, texto, tamanho, negrito=False, italico=False, sublinhado=False):
    r = p.add_run(texto)
    r.font.size = Pt(tamanho)
    r.bold, r.italic, r.underline = negrito, italico, sublinhado
    return r


def _cabecalho(doc, igreja, data, tema):
    centro = WD_ALIGN_PARAGRAPH.CENTER
    titulo = (tema or igreja or "Cantos da celebração").upper()
    if igreja and tema:
        _texto(_paragrafo(doc, depois=2, alinhamento=centro), igreja, 10)
    _texto(_paragrafo(doc, depois=2, alinhamento=centro), titulo, 24)
    final = _paragrafo(doc, depois=6, alinhamento=centro)
    if data:
        _texto(final, data_por_extenso(data), 14, negrito=True, sublinhado=True)
    _linha_embaixo(final, espessura=12)


def _parte(doc, rotulo, primeira):
    p = _paragrafo(doc, antes=0 if primeira else 8, depois=3)
    p.paragraph_format.keep_with_next = True
    _texto(p, rotulo.upper(), 16)
    _linha_embaixo(p)


def _titulo_canto(doc, numero, titulo):
    p = _paragrafo(doc, antes=2, depois=2)
    p.paragraph_format.keep_with_next = True
    _texto(p, f"{numero}) {titulo}", 11.5, negrito=True, sublinhado=True)


def _estrofe(doc, estrofe, ultima):
    p = _paragrafo(doc, depois=0 if ultima else 4)
    if estrofe["repeticao"]:
        _texto(p, LINHA_REPETE_REFRAO, 10, italico=True)
        return
    p.paragraph_format.keep_together = len(estrofe["linhas"]) <= ESTROFE_CURTA
    for i, linha in enumerate(estrofe["linhas"]):
        r = _texto(p, linha, 10, negrito=estrofe["refrao"])
        if i < len(estrofe["linhas"]) - 1:
            r.add_break(WD_BREAK.LINE)


def gerar_folha_docx(igreja: str | None, data: date | None, tema: str | None, musicas: list) -> bytes:
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = FONTE
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONTE)
    normal.font.size = Pt(10)

    _formatar_pagina(doc.sections[0])
    _cabecalho(doc, igreja, data, tema)

    corpo = doc.add_section(WD_SECTION.CONTINUOUS)
    _formatar_pagina(corpo)
    _colunas(corpo, 2)

    parte_anterior = None
    for numero, m in enumerate(musicas, start=1):
        if m["parte"] != parte_anterior:
            _parte(doc, ROTULOS[m["parte"]], primeira=parte_anterior is None)
            parte_anterior = m["parte"]
        _titulo_canto(doc, numero, m["titulo"])
        estrofes = analisar(m["letra"])
        for i, e in enumerate(estrofes):
            _estrofe(doc, e, ultima=i == len(estrofes) - 1)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
