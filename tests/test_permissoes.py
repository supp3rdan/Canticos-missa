"""Quem NÃO pode ver ou escrever folhas e treino_partes. Confere a migração em SQL."""
import pathlib
import re
import unittest

MIGRACAO = pathlib.Path(__file__).resolve().parent.parent / "supabase" / "migrations" / "20261209100000_inicial.sql"
TABELAS = ["folhas", "treino_partes"]


class PermissoesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRACAO.read_text(encoding="utf-8").lower()

    def test_rls_ligada_em_todas_as_tabelas(self):
        for t in TABELAS:
            self.assertIn(f"alter table public.{t} enable row level security", self.sql)

    def test_anonimo_e_autenticado_nao_recebem_privilegio(self):
        self.assertIn("revoke all on public.folhas, public.treino_partes from anon, authenticated", self.sql)

    def test_nenhuma_politica_libera_acesso_publico(self):
        self.assertNotIn("create policy", self.sql)

    def test_so_o_backend_recebe_grant(self):
        grants = [l for l in self.sql.splitlines() if l.strip().startswith("grant ")]
        self.assertTrue(grants)
        for linha in grants:
            self.assertTrue(linha.rstrip().endswith("to service_role;"), linha)

    def test_grant_explicito_para_cada_tabela(self):
        for t in TABELAS:
            self.assertTrue(re.search(rf"grant [^;]*on public\.{t} to service_role", self.sql), t)


if __name__ == "__main__":
    unittest.main()
