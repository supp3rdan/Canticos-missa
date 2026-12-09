import unittest

from lib import liturgia


class LiturgiaTest(unittest.TestCase):
    def test_ordem_segue_a_celebracao(self):
        esperado = ["entrada", "perdao", "gloria", "aclamacao", "ofertorio",
                    "santo", "cordeiro", "comunhao", "pos_comunhao", "final"]
        self.assertEqual(liturgia.PARTE_IDS, esperado)

    def test_ordenar_coloca_sem_parte_no_fim_e_mantem_ordem_relativa(self):
        musicas = [
            {"titulo": "A", "parte": "sem_parte"},
            {"titulo": "B", "parte": "final"},
            {"titulo": "C", "parte": "entrada"},
            {"titulo": "D", "parte": "sem_parte"},
        ]
        ordenadas = [m["titulo"] for m in liturgia.ordenar(musicas)]
        self.assertEqual(ordenadas, ["C", "B", "A", "D"])

    def test_normalizar_remove_acento_e_pontuacao(self):
        self.assertEqual(liturgia.normalizar("Pós-comunhão, Glória!"), "pos comunhao gloria")

    def test_palavras_chave_escolhem_a_parte_certa(self):
        self.assertEqual(liturgia.classificar_por_palavras("Vinde, povo de Deus, cantemos"), "entrada")
        self.assertEqual(liturgia.classificar_por_palavras("Glória a Deus nas alturas"), "gloria")
        self.assertEqual(liturgia.classificar_por_palavras("Aleluia, aleluia"), "aclamacao")

    def test_sem_palavra_conhecida_retorna_none(self):
        self.assertIsNone(liturgia.classificar_por_palavras("texto qualquer sem relação"))


if __name__ == "__main__":
    unittest.main()
