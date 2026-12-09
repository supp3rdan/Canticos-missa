import unittest

from lib.texto import limpar_letra, sugerir_titulo


class TextoTest(unittest.TestCase):
    def test_remove_marcadores_e_numeracao_coladas(self):
        bruto = "1. Vinde, povo de Deus\n• cantemos juntos\n- aleluia"
        self.assertEqual(limpar_letra(bruto), "Vinde, povo de Deus\ncantemos juntos\naleluia")

    def test_colapsa_linhas_em_branco_e_espacos(self):
        bruto = "  linha   um  \r\n\r\n\r\n\r\nlinha dois​\n\n"
        self.assertEqual(limpar_letra(bruto), "linha um\n\nlinha dois")

    def test_texto_vazio_volta_vazio(self):
        self.assertEqual(limpar_letra("   \n  "), "")

    def test_numero_no_inicio_sem_ponto_fica(self):
        self.assertEqual(limpar_letra("2 corações"), "2 corações")

    def test_titulo_sugerido_pula_rotulo_de_parte(self):
        self.assertEqual(sugerir_titulo("Refrão\nVinde\nfilhos"), "Vinde")
        self.assertEqual(sugerir_titulo("Vinde, Senhor Jesus Cristo, Filho de Deus,"), None)
        self.assertEqual(sugerir_titulo("Canto da Esperança\nNa noite escura"), "Canto da Esperança")

    def test_sem_titulo_quando_primeira_linha_e_longa(self):
        longa = "x" * 80
        self.assertIsNone(sugerir_titulo(longa + "\nlinha"))


if __name__ == "__main__":
    unittest.main()
