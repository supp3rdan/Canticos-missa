import unittest

try:
    import numpy as np
except ImportError:  # numpy não é dependência do app principal
    np = None

from ocr.agrupar import linhas


def caixa(x, y, w=100, h=30):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


class AgruparTest(unittest.TestCase):
    def test_caixas_na_mesma_altura_viram_uma_linha_na_ordem_de_x(self):
        caixas = [caixa(200, 10), caixa(20, 12)]
        self.assertEqual(linhas(caixas, ["comunhão", "Pão"]), ["Pão comunhão"])

    def test_linhas_sao_ordenadas_de_cima_para_baixo_mesmo_fora_de_ordem(self):
        caixas = [caixa(20, 100), caixa(20, 10), caixa(20, 55)]
        self.assertEqual(linhas(caixas, ["terceira", "primeira", "segunda"]), ["primeira", "segunda", "terceira"])

    def test_texto_vazio_e_ignorado(self):
        caixas = [caixa(20, 10), caixa(20, 60)]
        self.assertEqual(linhas(caixas, ["   ", "Glória"]), ["Glória"])

    def test_sem_caixas_volta_vazio(self):
        self.assertEqual(linhas(None, None), [])

    @unittest.skipIf(np is None, "numpy não instalado")
    def test_aceita_arrays_do_numpy_como_o_rapidocr_devolve(self):
        caixas = np.array([caixa(200, 10), caixa(20, 12)], dtype=float)
        textos = np.array(["comunhão", "Pão"])
        self.assertEqual(linhas(caixas, textos), ["Pão comunhão"])


if __name__ == "__main__":
    unittest.main()
