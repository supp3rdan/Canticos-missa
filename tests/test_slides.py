import unittest

from lib.slides import dividir_slides


class SlidesTest(unittest.TestCase):
    def test_estrofe_curta_vira_um_slide(self):
        letra = "linha 1\nlinha 2\nlinha 3"
        self.assertEqual(dividir_slides(letra), [["linha 1", "linha 2", "linha 3"]])

    def test_estrofe_longa_e_dividida_em_blocos_de_quatro(self):
        letra = "\n".join(f"l{i}" for i in range(1, 10))
        blocos = dividir_slides(letra)
        self.assertEqual([len(b) for b in blocos], [4, 4, 1])

    def test_estrofes_separadas_por_linha_em_branco(self):
        letra = "a1\na2\n\nb1\nb2"
        self.assertEqual(dividir_slides(letra), [["a1", "a2"], ["b1", "b2"]])

    def test_aceita_quebra_de_linha_windows_e_ignora_vazios(self):
        letra = "a1\r\na2\r\n\r\n\r\nb1"
        self.assertEqual(dividir_slides(letra), [["a1", "a2"], ["b1"]])


if __name__ == "__main__":
    unittest.main()
