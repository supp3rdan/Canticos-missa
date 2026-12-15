import unittest

from lib.estrofes import analisar


class EstrofesTest(unittest.TestCase):
    def test_sem_refrao_nada_em_negrito(self):
        e = analisar("a\nb\n\nc\nd")
        self.assertEqual([x["refrao"] for x in e], [False, False])

    def test_marcacao_explicita_some_e_marca_refrao(self):
        e = analisar("R: Vem Senhor\nVem\n\n1. estrofe")
        self.assertEqual(e[0]["linhas"], ["Vem Senhor", "Vem"])
        self.assertTrue(e[0]["refrao"])
        self.assertFalse(e[1]["refrao"])

    def test_palavra_comecando_com_r_nao_e_marcacao(self):
        e = analisar("Resplandece a luz\nno mundo")
        self.assertEqual(e[0]["linhas"][0], "Resplandece a luz")
        self.assertFalse(e[0]["refrao"])

    def test_repeticao_vira_volta_do_refrao(self):
        e = analisar("Glória\nGlória\n\n1. a\n\nglória\nGlória")
        self.assertTrue(e[0]["refrao"])
        self.assertFalse(e[0]["repeticao"])
        self.assertTrue(e[2]["repeticao"])

    def test_estrofe_sem_numero_entre_numeradas_e_refrao(self):
        e = analisar("Porque Ele vive\neu posso crer\n\n1. Deus enviou\n\n2. Um dia eu")
        self.assertEqual([x["refrao"] for x in e], [True, False, False])

    def test_coro_sem_pontuacao_e_letra_normal(self):
        e = analisar("Coro de anjos\ncanta ao Senhor")
        self.assertEqual(e[0]["linhas"][0], "Coro de anjos")
        self.assertFalse(e[0]["refrao"])

    def test_numerada_repetida_nao_vira_refrao(self):
        e = analisar("Refrão: Vem\n\n1. a\n\n1. a")
        self.assertEqual([x["refrao"] for x in e], [True, False, False])
        self.assertFalse(any(x["repeticao"] for x in e))

    def test_bis_isolado_nao_e_refrao(self):
        e = analisar("1. a\n\n(bis)\n\n2. b\n\n(bis)")
        self.assertFalse(any(x["refrao"] for x in e))

    def test_marca_sozinha_vale_para_o_bloco_seguinte(self):
        e = analisar("Refrão:\n\nVem Senhor\n\n1. a")
        self.assertEqual(e[0]["linhas"], ["Vem Senhor"])
        self.assertTrue(e[0]["refrao"])

    def test_so_marca_nao_gera_estrofe(self):
        self.assertEqual(analisar("Refrão:"), [])

    def test_letra_vazia(self):
        self.assertEqual(analisar(""), [])


if __name__ == "__main__":
    unittest.main()
