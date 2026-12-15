# Folha de cantos

> Cole as letras dos cantos e receba a folha da missa em Word, em duas colunas e na ordem da celebração, e os slides para o projetor em PowerPoint.

[![CI](https://github.com/supp3rdan/Canticos-missa/actions/workflows/ci.yml/badge.svg)](https://github.com/supp3rdan/Canticos-missa/actions/workflows/ci.yml)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)

## O problema

Toda semana, a equipe de canto monta à mão a folha que os fiéis acompanham na missa: copia as letras, põe na ordem da celebração, ajusta o nome da igreja, a data e o tema e tenta fazer tudo caber no papel. Depois repete o trabalho para montar os slides do projetor.

**Para quem:** equipes de canto, liturgia e secretarias de paróquia.
**O que resolve:** transforma as letras coladas (ou fotografadas) numa folha pronta para imprimir e nos slides, em poucos minutos.

## Demonstração

**Acesse:** [canticosmissa.vercel.app](https://canticosmissa.vercel.app)
**Login:** não precisa.

| Formulário no celular | Folha gerada (.docx) |
|---|---|
| ![Formulário com igreja, data, tema e a primeira música preenchidos](docs/screenshots/01-formulario.png) | ![Folha "Missa da Esperança" em duas colunas, com Entrada, Perdão e Ofertório e cantos numerados](docs/screenshots/02-folha-docx.png) |

Os dados dos prints são fictícios.

## O que faz

- **Ordem da missa automática:** você cola os cantos em qualquer ordem e a folha sai na sequência da celebração (entrada, perdão, glória, aclamação, ofertório, santo, cordeiro, comunhão, pós-comunhão, final).
- **Detecta a parte de cada canto** pela letra. Você pode escolher a parte à mão, e essa escolha sempre vale.
- **Folha em Word que economiza papel:** cabeçalho com tema e data por extenso, corpo em duas colunas, A4 com margens estreitas, cantos numerados e refrão em negrito. Quando o refrão volta, sai só "(Refrão)".
- **Slides em PowerPoint** (botão "Gerar slides", depois da folha), com até 4 linhas da letra por slide e letra grande para ler de longe.
- **Foto da letra (OCR):** tira o texto de uma imagem de até 4 MB. É opcional e roda num serviço à parte.
- **Folhas salvas:** as 20 mais recentes aparecem na página, para baixar de novo ou usar como base na próxima missa.
- **Avisa quando a letra é parecida com uma música já salva** (até 3 sugestões) e oferece a letra salva.

## Stack

| Camada | Tecnologia | Por quê |
|---|---|---|
| Front | HTML, CSS e JavaScript puro | Leve, abre rápido no celular e não precisa de build |
| Backend | Python + FastAPI | `python-docx` e `python-pptx` geram Word e PowerPoint de verdade |
| Classificação | TF-IDF + regressão logística, com palavras-chave como reserva | Roda em Python puro, sem LLM e sem custo por uso |
| Banco e arquivos | Supabase (Postgres com RLS e Storage privado) | A chave fica só no servidor; o navegador nunca fala com o banco |
| OCR | RapidOCR (ONNX) em contêiner Docker separado | O pacote é pesado demais para a função da Vercel |
| Deploy | Vercel (função Python) | Com o repositório ligado à Vercel, publica a cada push na `main` |

## Como rodar (instalação)

Requisitos: Python 3.12 ou mais novo e um projeto no [Supabase](https://supabase.com) (o plano grátis basta).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # preencha SUPABASE_URL e SUPABASE_SERVICE_KEY
```

No Supabase, abra **SQL Editor**, cole o conteúdo de [`supabase/migrations/20261209100000_inicial.sql`](supabase/migrations/20261209100000_inicial.sql) e clique em **Run**. Isso cria as tabelas `folhas` e `treino_partes` e o bucket privado `folhas`.

Para subir o site no seu computador:

```bash
pip install uvicorn python-dotenv
uvicorn api.index:app --reload --env-file .env
```

Abra http://localhost:8000.

| Comando | O que faz |
|---|---|
| `uvicorn api.index:app --reload --env-file .env` | servidor local (site e API) |
| `python -m unittest discover -s tests -p 'test_*.py' -v` | testes |
| `python scripts/treinar_modelo.py` | treina o classificador com os exemplos salvos; precisa de pelo menos 30 exemplos de 2 partes diferentes, de `requirements-treino.txt` e das variáveis do Supabase no ambiente |
| `bash scripts/check-projeto.sh` | verificação antes de publicar |

### Publicar na Vercel

1. Importe o repositório na Vercel. O `vercel.json` já configura a função Python.
2. Em **Settings → Environment Variables**, cadastre:

   | Variável | Onde pegar | Obrigatória |
   |---|---|---|
   | `SUPABASE_URL` | Supabase → **Connect** ou **Project Settings → Data API** → Project URL | sim |
   | `SUPABASE_SERVICE_KEY` | Supabase → **Project Settings → API Keys** → `service_role` (aba Legacy) ou Secret key | sim |
   | `OCR_URL` | URL pública do serviço de OCR | não |
   | `OCR_TOKEN` | uma chave longa que você inventa, igual à do serviço de OCR | não |

3. Faça um novo deploy (**Deployments → ⋯ → Redeploy**): as variáveis só valem para deploys novos.
4. Confira: `https://SEU-PROJETO.vercel.app/api/folhas` deve responder `[]` ou a lista de folhas.

A `SUPABASE_SERVICE_KEY` ignora o RLS e dá acesso total ao banco. Ela fica só na Vercel e no seu `.env`, nunca no código ou no GitHub.

### Publicar o OCR (opcional)

Sem `OCR_URL`, o botão "Adicionar imagem" avisa que a leitura não está configurada, e o resto do site funciona normalmente.

Para testar no seu computador (porta 8001, para não disputar a 8000 com o site):

```bash
docker build -f ocr/Dockerfile -t ocr-letras .   # a partir da raiz do repositório
docker run -p 8001:8000 -e OCR_TOKEN=uma-chave-longa ocr-letras
```

Para publicar, suba a mesma imagem num serviço com Docker (Render, Fly.io etc.) e cadastre na Vercel:
- `OCR_URL`: o endereço base do serviço, sem `/ocr` no final;
- `OCR_TOKEN`: o mesmo valor usado no serviço. Sempre defina um token: sem ele, qualquer pessoa pode usar o seu serviço de OCR.

## Regras de negócio

- A folha segue a ordem da celebração. Músicas sem parte definida vão para o fim, marcadas "Para revisar".
- A parte escolhida por quem usa sempre vale. O modelo só sugere quando não há escolha, e só com pelo menos 60% de confiança; abaixo disso, usa palavras-chave.
- Cada escolha explícita, ou correção depois de gerar, vira exemplo de treino.
- Na folha, o nome da parte aparece uma vez mesmo com vários cantos seguidos, e os cantos são numerados em sequência ("1) Título").
- Refrão sai em negrito. Ele é reconhecido pela marca "Refrão:", "R:" ou "Coro:", por estrofe repetida ou por estrofe sem número entre estrofes numeradas. A letra salva nunca é alterada: isso vale só para a impressão.
- Cada slide tem no máximo 4 linhas da letra (uma linha muito longa pode quebrar na tela). Música longa vira vários slides, com um slide de título antes.
- Ao corrigir a parte de uma música, a folha é gerada de novo e os slides antigos deixam de valer (é preciso gerar outros).

## Testes

São 70 testes com `unittest` (um deles, do OCR, só roda com NumPy instalado): ordem da missa, detecção de refrão e estrofes, layout da folha (duas colunas, numeração, negrito), divisão em slides, classificação, regras de correção, rotas da API e permissões no SQL (quem **não** pode ver as tabelas).

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

A CI (GitHub Actions) roda os testes a cada push e pull request. Não há teste contra o Supabase real.

## Limitações

- **Sem login:** qualquer pessoa com o link pode criar, ver e corrigir as folhas salvas, e as correções viram exemplos de treino. Não guarde nada sensível.
- **Classificador sem treino em produção:** enquanto `model/modelo_partes.json` não for gerado e enviado, a parte é detectada só por palavras-chave, que erram em letras fora do padrão. Confira antes de gerar.
- **Refrão por heurística:** letras sem marca nem repetição podem sair sem negrito.
- **OCR:** lê o texto da foto, mas não busca a música na internet. Foto torta, com sombra ou pouca luz piora a leitura. Aceita JPEG, PNG ou WebP de até 4 MB (HEIC não).
- **Formato testado no Word.** LibreOffice e Google Docs podem mostrar as colunas um pouco diferente.
- **Direitos autorais:** as letras são responsabilidade de quem usa. Cantos protegidos precisam de licença da paróquia.

## Privacidade

O site não pede nome, e-mail nem login. Ele guarda no Supabase o que você digita na folha (igreja, data, tema, títulos e letras) e os arquivos `.docx` e `.pptx` gerados, num bucket privado. Quando a parte de um canto é escolhida ou corrigida à mão, a letra e a parte também vão para a tabela `treino_partes`, usada para treinar o classificador. Fotos enviadas para OCR passam pela API e vão para o serviço de OCR configurado, que só as lê em memória: nenhum dos dois guarda a imagem. Conferir uma letra ("Limpar e conferir") não grava nada.

Para apagar dados, use o painel do Supabase. Apagar uma linha de `folhas` não apaga os arquivos no bucket `folhas` nem os exemplos em `treino_partes`: remova-os separadamente.

## Documentação

Índice de toda a documentação: [docs/INDICE.md](docs/INDICE.md).

## Autor

**Danrley Carvalho dos Santos** — licenciado em Computação, Itacoatiara-AM.
GitHub: [@supp3rdan](https://github.com/supp3rdan)

## Licença

[MIT](LICENSE)
