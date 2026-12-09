import unittest
from datetime import date

from lib import servico


class FakeDB:
    """Banco em memória com a mesma interface de lib/supa.py. Não há rede aqui."""

    def __init__(self):
        self.tabelas = {"folhas": [], "treino_partes": []}
        self.arquivos = {}

    def inserir(self, tabela, linha):
        linha = dict(linha)
        if tabela == "folhas":
            linha.setdefault("arquivo_pptx", None)
        self.tabelas[tabela].append(linha)
        return linha

    def atualizar(self, tabela, id_, campos):
        for linha in self.tabelas[tabela]:
            if linha["id"] == id_:
                linha.update(campos)
                return linha
        raise LookupError("não achei")

    def buscar_um(self, tabela, id_):
        return next((l for l in self.tabelas[tabela] if l["id"] == id_), None)

    def listar_colunas(self, tabela, colunas, limite=500):
        return [{"musicas": l["musicas"]} for l in self.tabelas[tabela]]

    def listar(self, tabela, limite=20):
        return list(reversed(self.tabelas[tabela]))[:limite]

    def enviar_arquivo(self, bucket, caminho, dados, tipo):
        self.arquivos[caminho] = dados

    def baixar_arquivo(self, bucket, caminho):
        return self.arquivos[caminho]


MUSICAS = [
    {"titulo": "Final bonito", "letra": "Ide em paz\nAmém"},
    {"titulo": "Entrada", "letra": "Vinde, povo de Deus\ncantemos", "parte": "entrada"},
]


class ServicoTest(unittest.TestCase):
    def test_criar_folha_ordena_detecta_e_guarda_arquivo(self):
        db = FakeDB()
        folha = servico.criar_folha(db, "Igreja X", date(2026, 12, 20), "Natal", MUSICAS)
        self.assertEqual([m["titulo"] for m in folha["musicas"]], ["Entrada", "Final bonito"])
        self.assertEqual(folha["musicas"][0]["origem"], "usuario")
        self.assertEqual(folha["musicas"][1]["parte"], "final")
        self.assertIn(folha["arquivo_docx"], db.arquivos)

    def test_escolha_explicita_vira_exemplo_de_treino(self):
        db = FakeDB()
        servico.criar_folha(db, None, None, None, MUSICAS)
        self.assertEqual(len(db.tabelas["treino_partes"]), 1)
        self.assertEqual(db.tabelas["treino_partes"][0]["parte"], "entrada")

    def test_gerar_slides_guarda_pptx_na_folha(self):
        db = FakeDB()
        folha = servico.criar_folha(db, "Igreja X", None, None, MUSICAS)
        atualizada = servico.gerar_slides(db, folha["id"])
        self.assertIsNotNone(atualizada["arquivo_pptx"])
        dados, media = servico.baixar(db, folha["id"], "pptx")
        self.assertTrue(dados.startswith(b"PK"))
        self.assertIn("presentationml", media)

    def test_corrigir_partes_regera_folha_e_zera_slides(self):
        db = FakeDB()
        folha = servico.criar_folha(db, "Igreja X", None, None, MUSICAS)
        servico.gerar_slides(db, folha["id"])
        indice_final = next(i for i, m in enumerate(folha["musicas"]) if m["parte"] == "final")
        atualizada = servico.corrigir_partes(db, folha["id"], [{"indice": indice_final, "parte": "santo"}])
        self.assertIsNone(atualizada["arquivo_pptx"])
        self.assertIn("santo", [m["parte"] for m in atualizada["musicas"]])
        self.assertEqual(db.tabelas["treino_partes"][-1]["parte"], "santo")

    def test_baixar_pptx_antes_de_gerar_falha_com_lookup_error(self):
        db = FakeDB()
        folha = servico.criar_folha(db, None, None, None, MUSICAS)
        with self.assertRaises(LookupError):
            servico.baixar(db, folha["id"], "pptx")

    def test_parte_invalida_ou_musica_vazia_falham(self):
        db = FakeDB()
        with self.assertRaises(ValueError):
            servico.criar_folha(db, None, None, None, [{"titulo": "X", "letra": "y", "parte": "inventada"}])
        with self.assertRaises(ValueError):
            servico.criar_folha(db, None, None, None, [{"titulo": "  ", "letra": "y"}])

    def test_analisar_letra_acha_musica_salva_parecida(self):
        db = FakeDB()
        servico.criar_folha(db, None, None, None, MUSICAS)
        analise = servico.analisar_letra(db, "Vinde, povo de Deus\n\ncantemos reunidos")
        self.assertEqual(analise["titulo_sugerido"], "Vinde, povo de Deus")
        self.assertEqual(analise["parecidas"][0]["titulo"], "Entrada")
        self.assertEqual(analise["texto"], "Vinde, povo de Deus\n\ncantemos reunidos")

    def test_analisar_letra_vazia_falha(self):
        with self.assertRaises(ValueError):
            servico.analisar_letra(FakeDB(), "   ")


if __name__ == "__main__":
    unittest.main()
