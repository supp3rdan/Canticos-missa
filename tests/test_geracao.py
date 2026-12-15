import unittest
from datetime import date
from io import BytesIO

from docx import Document
from docx.oxml.ns import qn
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
        self.assertIn("ADVENTO", textos)
        self.assertIn("13 de dezembro de 2026", textos)
        self.assertIn("ENTRADA", textos)
        self.assertIn("1) Canto Um", textos)
        self.assertIn("FINAL", textos)
        self.assertIn("2) Canto Dois", textos)
        self.assertLess(textos.index("1) Canto Um"), textos.index("2) Canto Dois"))

    def test_docx_corpo_em_duas_colunas_e_cabecalho_em_uma(self):
        doc = Document(BytesIO(gerar_folha_docx(None, None, None, MUSICAS)))
        num = [s._sectPr.find(qn("w:cols")).get(qn("w:num")) for s in doc.sections]
        self.assertEqual(len(doc.sections), 2)
        self.assertIn(num[0], (None, "1"))
        self.assertEqual(num[1], "2")

    def test_docx_parte_aparece_uma_vez_e_numeracao_segue_a_folha(self):
        musicas = [
            {"titulo": "A", "letra": "x", "parte": "entrada"},
            {"titulo": "B", "letra": "y", "parte": "entrada"},
            {"titulo": "C", "letra": "z", "parte": "ofertorio"},
        ]
        textos = [p.text for p in Document(BytesIO(gerar_folha_docx(None, None, None, musicas))).paragraphs]
        self.assertEqual(textos.count("ENTRADA"), 1)
        self.assertIn("2) B", textos)
        self.assertIn("3) C", textos)

    def test_docx_refrao_em_negrito_e_repeticao_resumida(self):
        letra = "Refrão:\nVem Senhor\nVem nos salvar\n\n1. Primeira\nestrofe\n\nVem Senhor\nVem nos salvar"
        doc = Document(BytesIO(gerar_folha_docx(None, None, None, [{"titulo": "T", "letra": letra, "parte": "entrada"}])))
        paragrafos = {p.text: p for p in doc.paragraphs}
        refrao = paragrafos["Vem Senhor\nVem nos salvar"]
        self.assertTrue(all(r.bold for r in refrao.runs))
        self.assertFalse(any(r.bold for r in paragrafos["1. Primeira\nestrofe"].runs))
        self.assertIn("(Refrão)", paragrafos)
        self.assertNotIn("Refrão:", paragrafos)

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
