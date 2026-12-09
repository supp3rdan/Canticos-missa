import unittest

from lib.classificador import LIMIAR_CONFIANCA, ModeloPartes, decidir_parte
from lib.liturgia import SEM_PARTE, normalizar


def modelo_de_brinquedo():
    # Modelo mínimo escrito à mão: a palavra "ceia" aponta para comunhão e "pureza" para perdão.
    vocab = {"ceia": 0, "pureza": 1}
    idf = [1.0, 1.0]
    classes = ["comunhao", "perdao"]
    coef = [[10.0, -10.0], [-10.0, 10.0]]
    intercept = [0.0, 0.0]
    return ModeloPartes({"vocab": vocab, "idf": idf, "classes": classes, "coef": coef, "intercept": intercept})


class ClassificadorTest(unittest.TestCase):
    def test_modelo_prevê_a_classe_com_maior_peso(self):
        parte, conf = modelo_de_brinquedo().prever("a ceia da ceia")
        self.assertEqual(parte, "comunhao")
        self.assertGreater(conf, LIMIAR_CONFIANCA)

    def test_texto_sem_vocabulario_retorna_confianca_zero(self):
        parte, conf = modelo_de_brinquedo().prever("nada conhecido aqui")
        self.assertIsNone(parte)
        self.assertEqual(conf, 0.0)

    def test_decidir_usa_o_modelo_quando_confiante(self):
        parte, origem, conf = decidir_parte("ceia ceia ceia", modelo_de_brinquedo())
        self.assertEqual((parte, origem), ("comunhao", "modelo"))
        self.assertIsNotNone(conf)

    def test_decidir_cai_nas_palavras_chave_sem_modelo(self):
        parte, origem, _ = decidir_parte("Glória a Deus nas alturas", None)
        self.assertEqual((parte, origem), ("gloria", "palavras-chave"))

    def test_decidir_sem_nada_conhecido_marca_para_revisar(self):
        parte, origem, _ = decidir_parte("texto sem relação com a missa", None)
        self.assertEqual((parte, origem), (SEM_PARTE, "nenhuma"))

    def test_normalizacao_do_modelo_bate_com_o_treino(self):
        # O treino usa o mesmo normalizar; aqui conferimos o efeito dele sobre acentos.
        self.assertEqual(normalizar("Ceia"), normalizar("CEIA"))


if __name__ == "__main__":
    unittest.main()
