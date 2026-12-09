#!/usr/bin/env bash
# check-projeto.sh — portão de entrega: só entregar/publicar se passar.
# Uso: bash scripts/check-projeto.sh [--rapido]
#   --rapido        pula tipos, testes e build (a CI já roda esses passos separadamente)
#   PULAR_BUILD=1   pula o build (ex.: build que reescreve arquivos no lugar, como no Proff)
#   CHECAR_LINKS_WEB=1  também testa os links http(s) do README (precisa de internet)
# Não altera arquivos do projeto (o build pode gerar dist/.next, como sempre).
set -uo pipefail

RAPIDO=0; [ "${1:-}" = "--rapido" ] && RAPIDO=1
FALHAS=0; AVISOS=0
ok()    { printf '  \033[32m✔\033[0m %s\n' "$1"; }
falha() { printf '  \033[31m✘\033[0m %s\n' "$1"; FALHAS=$((FALHAS+1)); }
aviso() { printf '  \033[33m!\033[0m %s\n' "$1"; AVISOS=$((AVISOS+1)); }
etapa() { printf '\n\033[1m%s\033[0m\n' "$1"; }
rodar() { # rodar "descrição" comando...
  local d="$1"; shift
  local log; log="$(mktemp)"
  if "$@" >"$log" 2>&1; then ok "$d"; else falha "$d (últimas linhas abaixo)"; tail -n 25 "$log" | sed 's/^/      /'; fi
  rm -f "$log"
}
tem_script() { [ -f package.json ] && node -e "process.exit(require('./package.json').scripts?.['$1'] ? 0 : 1)" 2>/dev/null; }

EH_GIT=0; git rev-parse --is-inside-work-tree >/dev/null 2>&1 && EH_GIT=1
versionados() { if [ $EH_GIT = 1 ]; then git ls-files; else find . -type f -not -path './node_modules/*' -not -path './.git/*' | sed 's|^\./||'; fi; }

# ---------------------------------------------------------------- 1. segredos
etapa "1. Segredos"
ENVS="$(versionados | grep -E '(^|/)\.env($|\.)' | grep -vE '\.env\.example$')"
[ -n "$ENVS" ] && falha "arquivo .env versionado: $(echo "$ENVS" | tr '\n' ' ') — remova do git e revogue as chaves" || ok "nenhum .env versionado"
if [ -f .gitignore ] && grep -qE '^\.env' .gitignore; then ok ".gitignore cobre .env"; else falha ".gitignore não cobre .env (use templates/gitignore)"; fi

PADROES='gsk_[A-Za-z0-9]{20,}|sk-or-v1-[a-f0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|sb_secret_[A-Za-z0-9_-]{15,}|sk-(proj-)?[A-Za-z0-9]{32,}|ghp_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----'
ACHADOS="$(versionados | grep -vE '\.(png|jpe?g|gif|webp|ico|woff2?|ttf|pdf|zip)$|(package-lock\.json|yarn\.lock|pnpm-lock\.yaml)$' \
  | while read -r f; do [ -f "$f" ] && grep -nIE "$PADROES" "$f" 2>/dev/null | sed "s|^|$f:|" | cut -c1-90; done)"
[ -n "$ACHADOS" ] && { falha "possível chave em arquivo versionado:"; echo "$ACHADOS" | head -10 | sed 's/^/      /'; } || ok "nenhum padrão de chave em arquivos versionados"

# service_role no front
FRONT="$(versionados | grep -E '^(public|src|components|app)/' | grep -vE '/api/|route\.(t|j)s$|actions?\.(t|j)s$|\.server\.(t|j)s$' \
  | while read -r f; do [ -f "$f" ] && grep -lIE 'SERVICE_ROLE|service_role' "$f" 2>/dev/null; done)"
[ -n "$FRONT" ] && falha "service_role citado em arquivo de front: $(echo "$FRONT" | tr '\n' ' ')" || ok "service_role fora do front"
grep -rqE 'NEXT_PUBLIC_[A-Z_]*(SERVICE|SECRET)|VITE_[A-Z_]*(SERVICE|SECRET)' --include='*.ts' --include='*.tsx' --include='*.js' --include='.env.example' --exclude-dir=node_modules . 2>/dev/null \
  && falha "variável secreta com prefixo público (NEXT_PUBLIC_/VITE_)" || ok "nenhum segredo com prefixo público"

if [ -f .env.example ]; then
  REAIS="$(grep -nE "$PADROES" .env.example)"
  [ -n "$REAIS" ] && falha ".env.example parece ter chave real" || ok ".env.example só com exemplos"
fi

# ---------------------------------------------------------------- 2. arquivos obrigatórios
etapa "2. Arquivos obrigatórios"
for f in README.md LICENSE; do [ -f "$f" ] && ok "$f" || falha "falta $f"; done
{ [ -f CLAUDE.md ] || [ -f AGENTS.md ] || [ -f .claude/CLAUDE.md ]; } && ok "CLAUDE.md/AGENTS.md" || falha "falta CLAUDE.md ou AGENTS.md"
[ -f docs/INDICE.md ] && ok "docs/INDICE.md" || falha "falta docs/INDICE.md"
[ -d .github/workflows ] && ok "CI em .github/workflows" || falha "falta CI (.github/workflows/ci.yml)"
[ -f LICENSE ] && ! grep -q 'MIT License' LICENSE && aviso "LICENSE não é MIT"
[ -f package.json ] && ! [ -f .env.example ] && grep -rqE 'process\.env\.|import\.meta\.env\.' --include='*.ts' --include='*.js' --include='*.tsx' --exclude-dir=node_modules . 2>/dev/null \
  && falha "o código lê variáveis de ambiente mas falta .env.example"
SHOTS=$(find docs/screenshots -maxdepth 1 -type f \( -name '*.png' -o -name '*.jpg' -o -name '*.jpeg' -o -name '*.webp' \) 2>/dev/null | wc -l | tr -d ' ')
[ "$SHOTS" -ge 2 ] && ok "$SHOTS prints em docs/screenshots" || falha "docs/screenshots precisa de 2 prints reais (tem $SHOTS)"

# migrations: RLS em toda tabela
MIGS="$(ls supabase/migrations/*.sql 2>/dev/null)"
if [ -n "$MIGS" ]; then
  # shellcheck disable=SC2086
  TABS="$(cat $MIGS | grep -ioE 'create table( if not exists)? +(public\.)?[a-z_"]+' | awk '{print $NF}' | tr -d '"' | sed 's/^public\.//' | sort -u)"
  SEM=""; for t in $TABS; do
    # shellcheck disable=SC2086
    grep -qiE "alter table( if exists)? +(public\.)?\"?$t\"? +enable row level security" $MIGS || SEM="$SEM $t"
  done
  [ -n "$SEM" ] && falha "tabelas sem RLS:$SEM" || ok "RLS ligada em todas as tabelas ($(echo $TABS | wc -w | tr -d ' '))"
  SEMG=""; for t in $TABS; do
    # shellcheck disable=SC2086
    grep -qiE "(^|[;[:space:]])grant [^;]* on (table )?([^;]*[ ,])?(public\.)?\"?$t\"?([^a-z_]|$)" $MIGS || SEMG="$SEMG $t"
  done
  [ -n "$SEMG" ] && falha "tabelas sem grant explícito:$SEMG" || ok "grant explícito em todas as tabelas"
  TESTES="$(find . -path ./node_modules -prune -o -type f \( -path '*/test/*' -o -path '*/tests/*' -o -path '*/__tests__/*' -o -name '*.test.*' -o -name '*.spec.*' -o -name 'test_*.py' \) -print 2>/dev/null)"
  SEMT=""; for t in $TABS; do
    # shellcheck disable=SC2086
    [ -n "$TESTES" ] && grep -qwi "$t" $TESTES 2>/dev/null || SEMT="$SEMT $t"
  done
  [ -n "$SEMT" ] && falha "tabelas sem teste de quem NÃO vê (nome não aparece em nenhum teste):$SEMT" || ok "toda tabela aparece nos testes de permissão"
  for m in $MIGS; do basename "$m" | grep -qE '^[0-9]{4,}_' || aviso "migration sem número no nome: $m"; done
fi

# GitHub Pages
if [ -f .github/workflows/pages.yml ] || { ! [ -f package.json ] && [ -f index.html ]; }; then
  { [ -f .nojekyll ] || [ -f public/.nojekyll ]; } && ok ".nojekyll presente" || falha "falta .nojekyll (raiz, ou public/ no Vite)"
  [ -f .github/workflows/pages.yml ] && ok "workflow de deploy do Pages" || aviso "sem .github/workflows/pages.yml (templates/pages.yml)"
fi
[ -f scripts/prints.mjs ] || aviso "sem scripts/prints.mjs (teste de 320/390 px e prints)"

# ---------------------------------------------------------------- 3. README
etapa "3. README"
if [ -f README.md ]; then
  # nome da seção = regex de títulos aceitos
  for s in 'problema' 'demonstra' 'stack|tecnologia' 'como rodar|execução local|rodar localmente|instala' 'regras de neg' 'testes' 'limita'; do
    grep -qiE "^#+ .*($s)" README.md && ok "seção: ${s%%|*}" || falha "README sem seção '${s%%|*}'"
  done
  grep -qE '\{\{[A-Z_]+' README.md && falha "README ainda tem campos {{...}} do template"
  grep -qiE 'print[s]? pendente|screenshot pendente|imagem pendente' README.md && falha "README com print pendente: prints reais são obrigatórios"
  PH="$(grep -oE '\[ADICIONAR[^]]*\]' README.md | sort -u | tr '\n' ' ')"
  [ -n "$PH" ] && aviso "placeholders para o dono preencher: $PH"
  # links relativos
  QUEBRADOS=""
  while read -r alvo; do
    a="${alvo%%#*}"; a="${a%% *}"; [ -z "$a" ] && continue
    [ -e "$a" ] || QUEBRADOS="$QUEBRADOS $a"
  done < <(grep -oE '\]\([^)]+\)' README.md | sed -E 's/^\]\(//; s/\)$//' | grep -vE '^(https?:|mailto:|#)')
  [ -n "$QUEBRADOS" ] && falha "links relativos quebrados no README:$QUEBRADOS" || ok "links relativos do README existem"
  if [ "${CHECAR_LINKS_WEB:-0}" = 1 ] && command -v curl >/dev/null; then
    while read -r u; do
      c=$(curl -sL -o /dev/null -w '%{http_code}' --max-time 15 "$u")
      [ "$c" -ge 200 ] && [ "$c" -lt 400 ] && ok "link $u ($c)" || falha "link $u respondeu $c"
    done < <(grep -oE 'https?://[^) ">]+' README.md | grep -vE 'img\.shields\.io|/badge\.svg' | sort -u)
  fi
  grep -qiE 'https?://[^ )]*(vercel\.app|github\.io)|https?://' README.md || aviso "README sem link de demo"
fi

# ---------------------------------------------------------------- 4. caracteres invisíveis
etapa "4. Caracteres problemáticos"
INV="$(versionados | grep -E '\.(js|mjs|ts|tsx|jsx|py|html|css|sql)$' | while read -r f; do
  [ -f "$f" ] && LC_ALL=C.UTF-8 grep -lP '[\x{2028}\x{2029}\x{200B}\x{FEFF}]' "$f" 2>/dev/null; done)"
[ -n "$INV" ] && falha "U+2028/U+2029/U+200B/BOM em: $(echo "$INV" | tr '\n' ' ') (use escape \\u2028)" || ok "sem caracteres invisíveis no código"

# ---------------------------------------------------------------- git: autoria
if [ $EH_GIT = 1 ] && git rev-parse HEAD >/dev/null 2>&1; then
  etapa "Git (autoria)"
  IA="$(git log -50 --format='%H %an <%ae>%n%b' | grep -iE 'co-authored-by:.*(claude|anthropic)|generated with \[?claude|^[0-9a-f]{40} .*(claude|anthropic)' | head -3)"
  [ -n "$IA" ] && { falha "commits com Claude como autor/coautor ou rodapé de IA (últimos 50):"; echo "$IA" | cut -c1-100 | sed 's/^/      /'; } || ok "commits só no nome do dono"
  NOME_GIT="$(git config user.name)"; [ -n "$NOME_GIT" ] && ok "autor configurado: $NOME_GIT" || aviso "git user.name vazio: configure o nome do dono antes de commitar"
fi

# ---------------------------------------------------------------- 5. tipos, testes, build
if [ $RAPIDO = 0 ]; then
  etapa "5. Tipos, testes e build"
  if [ -f package.json ]; then
    [ -d node_modules ] || rodar "instalar dependências" bash -c '[ -f package-lock.json ] && npm ci || npm install'
    if [ -f tsconfig.json ]; then
      if tem_script typecheck; then rodar "tipos (npm run typecheck)" npm run typecheck; else rodar "tipos (tsc --noEmit)" npx --no-install tsc --noEmit; fi
    fi
    tem_script lint && rodar "lint" npm run lint
    if tem_script test; then rodar "testes (npm test)" npm test; else falha "package.json sem script test"; fi
    if [ "${PULAR_BUILD:-0}" = 1 ]; then aviso "build pulado (PULAR_BUILD=1)"
    elif tem_script build; then rodar "build" npm run build
    else aviso "sem script build"; fi
  else
    aviso "sem package.json: projeto estático — fazer o checklist manual de references/usabilidade.md"
    [ -f index.html ] && ok "index.html" || falha "falta index.html"
  fi
  if [ -f requirements.txt ] && ls test/test_*.py tests/test_*.py >/dev/null 2>&1 \
     && ! { [ -f package.json ] && grep -q unittest package.json; }; then
    D=test; [ -d tests ] && ! [ -d test ] && D=tests
    rodar "testes Python (unittest)" python3 -m unittest discover -s "$D" -p 'test_*.py'
  fi
fi

# ---------------------------------------------------------------- resultado
echo
if [ $FALHAS -eq 0 ]; then
  printf '\033[32mRESULTADO: PASSOU\033[0m (%d aviso(s))\n' "$AVISOS"; exit 0
else
  printf '\033[31mRESULTADO: FALHOU\033[0m — %d falha(s), %d aviso(s). Não entregar até corrigir.\n' "$FALHAS" "$AVISOS"; exit 1
fi
