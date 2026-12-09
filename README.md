# Folha de cantos

## Problema

Na celebração, os fiéis precisam acompanhar as letras dos cantos, na ordem da missa. Montar essa folha à mão, com o nome da igreja, a data e o tema, e depois fazer os slides para o projetor, dá muito trabalho toda semana.

Este site recebe as letras, identifica a parte da celebração de cada canto (entrada, perdão, glória, aclamação, ofertório, santo, cordeiro, comunhão, pós-comunhão, final), gera a folha em `.docx` e os slides em `.pptx`, e guarda cada folha para reutilizar depois.

## Demonstração

Ainda não publicada. Quando estiver no ar, o link e os dois prints reais vão aqui.

- Link: [ADICIONAR link da Vercel]
- Prints: `docs/screenshots/` [ADICIONAR 2 prints reais]

## Stack

- **Backend:** Python com FastAPI, em funções serverless da Vercel.
- **Geração:** `python-docx` (folha) e `python-pptx` (slides).
- **Classificação:** TF-IDF + regressão logística (scikit-learn no treino; previsão em Python puro no backend). Enquanto não há exemplos suficientes, usa palavras-chave.
- **Banco e arquivos:** Supabase (Postgres com RLS e Storage privado).
- **OCR de imagens:** RapidOCR (ONNX) em um serviço separado, em `ocr/`, com Dockerfile. Fica fora da Vercel porque o pacote de OCR sozinho passa do limite de 250 MB da função.
- **Front:** HTML, CSS e JS puro, sem framework.
- **Sem LLM.**

## Como rodar

Requisitos: Python 3.12+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # preencha SUPABASE_URL e SUPABASE_SERVICE_KEY
```

Para treinar o modelo (depois de ter exemplos em `treino_partes`):

```bash
pip install -r requirements-treino.txt
python scripts/treinar_modelo.py            # ou --csv exemplos.csv
```

Para publicar: conecte o repositório à Vercel e cadastre as variáveis `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `OCR_URL` e `OCR_TOKEN`. Rode a migração em `supabase/migrations/` no projeto Supabase.

Para publicar o OCR (serviço separado, com Docker, por exemplo no Render ou Fly.io):

```bash
docker build -f ocr/Dockerfile -t ocr-letras .   # a partir da raiz do repositório
docker run -p 8000:8000 -e OCR_TOKEN=uma-chave-longa ocr-letras
```

Use a mesma `OCR_TOKEN` na Vercel e no serviço. A URL pública do serviço vai em `OCR_URL`. Sem `OCR_URL`, o botão "Adicionar imagem" responde que a leitura não está configurada, e o resto do site funciona normalmente.

## Regras de negócio

- A folha segue a ordem da celebração. Músicas sem parte definida vão para o fim, marcadas "Para revisar".
- Se quem usa escolhe a parte, essa escolha vale. O modelo só sugere quando não há escolha.
- O modelo sugere uma parte só com confiança de pelo menos 60%. Abaixo disso, usa palavras-chave.
- Cada escolha explícita, ou correção depois da geração, vira exemplo de treino.
- Cada slide tem no máximo 4 linhas. Uma música longa é dividida em vários slides, com um slide de título antes.
- Ao corrigir a parte de uma música, a folha é regerada e o slide antigo é descartado.
- Folhas e slides ficam guardados e podem ser baixados de novo ou usados como base para outra celebração.
- Sem login. Qualquer pessoa com o link pode criar e ver folhas.

## Testes

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

Os testes cobrem ordem da missa, divisão em slides, classificação, geração de `.docx` e `.pptx`, regras de correção e permissões no SQL. Não há teste contra o Supabase real.

## Limitações

- Sem login: quem tem o link pode ver e criar folhas. Não serve para dados sensíveis.
- O OCR lê o texto da foto, mas não identifica a música por catálogo na internet. Ele só reconhece músicas que já estão salvas no sistema e sugere título pela primeira linha.
- A qualidade depende da foto: letra torta, sombra ou pouca luz pioram a leitura. Confira sempre o texto antes de gerar a folha.
- Fotos em HEIC (formato padrão de alguns celulares) não são aceitas. Use JPEG, PNG ou WebP.
- Sem o modelo treinado, a classificação depende só de palavras-chave, que erram em letras fora do padrão.
- Os textos das músicas são de responsabilidade de quem usa. Cantos protegidos por direitos autorais precisam de licença da paróquia.
- Não verificado nesta sessão: deploy na Vercel, deploy do serviço OCR num host real, conexão real com o Supabase, aparência dos slides no projetor.

## Licença

MIT. Veja [LICENSE](LICENSE).
