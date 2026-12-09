# CLAUDE.md — Folha de cantos

Site em Python que gera folha de cantos (.docx) e slides (.pptx) de missa, na ordem da celebração católica. Sem LLM. Tudo no backend.

## Comandos
- Testes: `python -m unittest discover -s tests -p 'test_*.py' -v`
- Rodar local (API): `uvicorn api.index:app --reload` (com `.env` preenchido)
- Treino do modelo: `python scripts/treinar_modelo.py` (requer `requirements-treino.txt`)
- Portão de entrega: `bash scripts/check-projeto.sh`

## Estrutura
- `api/index.py`: rotas FastAPI em `/api` (entrada da Vercel).
- `lib/`: regras puras e integrações. `liturgia.py` (ordem e palavras-chave), `slides.py` (divisão), `classificador.py` (modelo JSON + decisão), `docx_folha.py`, `pptx_slides.py`, `supa.py` (REST do Supabase), `servico.py` (casos de uso).
- `model/modelo_partes.json`: pesos gerados pelo treino. Ausente = só palavras-chave.
- `index.html`, `style.css`, `app.js`: front estático na raiz, sem acesso direto ao Supabase.
- `supabase/migrations/`: tabelas `folhas` e `treino_partes`, bucket `folhas`. RLS ligada, sem acesso para anon.

## Regras
- pt-BR em código, UI e docs. Datas no fuso America/Manaus.
- Nenhum segredo no front. `SUPABASE_SERVICE_KEY` só no servidor. `.env` nunca no git.
- Toda tabela nova: RLS, grant explícito só para `service_role`, e teste que confere quem NÃO vê.
- Não adicionar dependência sem aprovação.
- Escolha de parte pelo usuário vira exemplo de treino (`treino_partes`).
- Commits e PRs só no nome do dono (supp3rdan). Sem coautoria de IA e sem rodapé de ferramenta.
- Push direto na `main` só com autorização.

## Sintoma | Causa | Regra
- Slide com texto cortado | linha longa demais para 48 pt | máximo de 4 linhas por slide (`MAX_LINHAS`).
- Modelo não aparece em produção | `model/` não incluído no bundle | `includeFiles` no `vercel.json`.
