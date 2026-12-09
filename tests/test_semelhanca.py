import unittest

from lib.semelhanca import parecidas

SALVAS = [
    {"titulo": "Vinde, Povo de Deus", "letra": "Vinde povo de Deus cantemos reunidos na casa", "parte": "entrada"},
    {"titulo": "Glória a Deus", "letra": "Glória a Deus nas alturas e paz na terra", "parte": "gloria"},
    {"titulo": "Vinde, Povo de Deus", "letra": "Vinde povo de Deus cantemos reunidos na casa", "parte": "entrada"},
]


class SemelhancaTest(unittest.TestCase):
    def test_encontra_pelo_titulo_parecido_sem_repetir(self):
        r = parecidas("Vinde povo de Deus", SALVAS)
        self.assertEqual([m["titulo"] for m in r], ["Vinde, Povo de Deus"])

    def test_encontra_pelas_palavras_da_letra(self):
        r = parecidas("Glória a Deus nas alturas, paz na terra", SALVAS)
        self.assertEqual(r[0]["titulo"], "Glória a Deus")

    def test_musica_diferente_nao_aparece(self):
        self.assertEqual(parecidas("texto completamente diferente sobre outro assunto", SALVAS), [])

    def test_sem_musicas_salvas_volta_lista_vazia(self):
        self.assertEqual(parecidas("Vinde povo de Deus", []), [])


if __name__ == "__main__":
    unittest.main()
