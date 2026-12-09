"""Folha de cantos em .docx, na ordem da celebração."""
from datetime import date
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from .liturgia import ROTULOS


def _centralizado(doc, texto, tamanho, negrito=False, italico=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(texto)
    r.font.size = Pt(tamanho)
    r.bold = negrito
    r.italic = italico


def gerar_folha_docx(igreja: str | None, data: date | None, tema: str | None, musicas: list) -> bytes:
    doc = Document()
    doc.styles["Normal"].font.size = Pt(14)
    _centralizado(doc, igreja or "Cantos da celebração", 22, negrito=True)
    if tema:
        _centralizado(doc, tema, 16, italico=True)
    if data:
        _centralizado(doc, data.strftime("%d/%m/%Y"), 14)
    for m in musicas:
        doc.add_heading(f"{ROTULOS[m['parte']]}: {m['titulo']}", level=2)
        for linha in m["letra"].splitlines():
            p = doc.add_paragraph(linha)
            p.paragraph_format.space_after = Pt(0)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
