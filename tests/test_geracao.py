import unittest
from datetime import date
from io import BytesIO

from docx import Document
from pptx import Presentation

from lib.docx_folha import gerar_folha_docx
from lib.pptx_slides import gerar_slides_pptx

MUSICAS = [
    {"titulo": "Canto Um", "letra": "a1\na2\na3\n\nb1\nb2\nb3", "parte": "entrada"},
    {"titulo": "Canto Dois", "letra": "c1\nc2", "parte": "final"},
]


class GeracaoTest(unittest.TestCase):
    def test_docx_tem_cabecalho_e_musicas_na_ordem_recebida(self):
        dados = gerar_folha_docx("Igreja Teste", date(2026, 12, 13), "Advento", MUSICAS)
        doc = Document(BytesIO(dados))
        textos = [p.text for p in doc.paragraphs]
        self.assertIn("Igreja Teste", textos)
        self.assertIn("Advento", textos)
        self.assertIn("13/12/2026", textos)
        self.assertIn("Entrada: Canto Um", textos)
        self.assertIn("Final: Canto Dois", textos)
        self.assertLess(textos.index("Entrada: Canto Um"), textos.index("Final: Canto Dois"))

    def test_pptx_tem_capa_titulo_e_um_slide_por_bloco(self):
        dados = gerar_slides_pptx("Igreja Teste", "Advento", MUSICAS)
        prs = Presentation(BytesIO(dados))
        # capa + (título + 2 blocos) da primeira + (título + 1 bloco) da segunda
        self.assertEqual(len(prs.slides), 1 + 3 + 2)

    def test_pptx_usa_o_rotulo_da_parte_em_destaque(self):
        dados = gerar_slides_pptx(None, None, MUSICAS)
        prs = Presentation(BytesIO(dados))
        textos = []
        for slide in prs.slides:
            for forma in slide.shapes:
                if forma.has_text_frame:
                    textos.append(forma.text_frame.text)
        self.assertIn("Entrada\nCanto Um", textos)  # rótulo em destaque e título no mesmo bloco
        self.assertIn("Cantos da celebração", textos)


if __name__ == "__main__":
    unittest.main()
