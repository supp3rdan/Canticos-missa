"""Slides em .pptx para projetor: fundo preto, texto grande e centralizado."""
from io import BytesIO

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from .liturgia import ROTULOS
from .slides import MAX_LINHAS, dividir_slides

BRANCO = RGBColor(0xFF, 0xFF, 0xFF)
PRETO = RGBColor(0x00, 0x00, 0x00)
DOURADO = RGBColor(0xF2, 0xC1, 0x4E)


def _slide(prs, linhas, tamanho, destaque=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # layout em branco
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = PRETO
    caixa = slide.shapes.add_textbox(Inches(0.6), Inches(0.5), Inches(12.1), Inches(6.5))
    tf = caixa.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    primeiro = True
    if destaque:
        p = tf.paragraphs[0]
        primeiro = False
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = destaque
        r.font.size = Pt(32)
        r.font.bold = True
        r.font.color.rgb = DOURADO
    for linha in linhas:
        p = tf.paragraphs[0] if primeiro else tf.add_paragraph()
        primeiro = False
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = linha
        r.font.size = Pt(tamanho)
        r.font.color.rgb = BRANCO
    return slide


def gerar_slides_pptx(igreja: str | None, tema: str | None, musicas: list, max_linhas: int = MAX_LINHAS) -> bytes:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    _slide(prs, [igreja or "Cantos da celebração"], 60, destaque=tema)
    for m in musicas:
        _slide(prs, [m["titulo"]], 60, destaque=ROTULOS[m["parte"]])
        for bloco in dividir_slides(m["letra"], max_linhas):
            _slide(prs, bloco, 48)
    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()
