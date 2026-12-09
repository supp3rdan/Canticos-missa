"""Cliente mínimo do Supabase (REST e Storage) com httpx. Só usado pelo backend.

A chave é a de servidor (SUPABASE_SERVICE_KEY). Nunca vai para o navegador.
"""
import os

import httpx


class Supabase:
    def __init__(self, url=None, chave=None, cliente=None):
        self.url = (url or os.environ["SUPABASE_URL"]).rstrip("/")
        self.chave = chave or os.environ["SUPABASE_SERVICE_KEY"]
        self.http = cliente or httpx.Client(timeout=20)

    def _h(self, extra=None):
        cabecalhos = {"apikey": self.chave, "Authorization": f"Bearer {self.chave}"}
        cabecalhos.update(extra or {})
        return cabecalhos

    def inserir(self, tabela, linha):
        r = self.http.post(
            f"{self.url}/rest/v1/{tabela}",
            headers=self._h({"Prefer": "return=representation", "Content-Type": "application/json"}),
            json=linha,
        )
        r.raise_for_status()
        return r.json()[0]

    def atualizar(self, tabela, id_, campos):
        r = self.http.patch(
            f"{self.url}/rest/v1/{tabela}",
            params={"id": f"eq.{id_}"},
            headers=self._h({"Prefer": "return=representation", "Content-Type": "application/json"}),
            json=campos,
        )
        r.raise_for_status()
        return r.json()[0]

    def buscar_um(self, tabela, id_):
        r = self.http.get(
            f"{self.url}/rest/v1/{tabela}", params={"id": f"eq.{id_}", "select": "*"}, headers=self._h()
        )
        r.raise_for_status()
        linhas = r.json()
        return linhas[0] if linhas else None

    def listar(self, tabela, limite=20):
        r = self.http.get(
            f"{self.url}/rest/v1/{tabela}",
            params={"select": "id,igreja,data,tema,criada_em", "order": "criada_em.desc", "limit": str(limite)},
            headers=self._h(),
        )
        r.raise_for_status()
        return r.json()

    def listar_colunas(self, tabela, colunas, limite=500):
        r = self.http.get(
            f"{self.url}/rest/v1/{tabela}",
            params={"select": colunas, "limit": str(limite)},
            headers=self._h(),
        )
        r.raise_for_status()
        return r.json()

    def enviar_arquivo(self, bucket, caminho, dados, tipo):
        r = self.http.post(
            f"{self.url}/storage/v1/object/{bucket}/{caminho}",
            headers=self._h({"Content-Type": tipo, "x-upsert": "true"}),
            content=dados,
        )
        r.raise_for_status()

    def baixar_arquivo(self, bucket, caminho):
        r = self.http.get(f"{self.url}/storage/v1/object/{bucket}/{caminho}", headers=self._h())
        r.raise_for_status()
        return r.content
