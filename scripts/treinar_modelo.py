"""Treina o modelo de partes e grava model/modelo_partes.json.

Uso (requer requirements-treino.txt):
  python scripts/treinar_modelo.py              # lê treino_partes do Supabase
  python scripts/treinar_modelo.py --csv x.csv  # colunas: letra,parte

Precisa de pelo menos 30 exemplos e 2 partes diferentes. Abaixo disso, o backend
continua usando só as palavras-chave.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from lib.liturgia import PARTE_IDS, normalizar  # noqa: E402

MINIMO_EXEMPLOS = 30


def carregar_csv(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return [(r["letra"], r["parte"]) for r in csv.DictReader(f)]


def carregar_supabase():
    from lib.supa import Supabase

    db = Supabase()
    r = db.http.get(
        f"{db.url}/rest/v1/treino_partes",
        params={"select": "letra,parte", "limit": "100000"},
        headers=db._h(),
    )
    r.raise_for_status()
    return [(x["letra"], x["parte"]) for x in r.json()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    args = ap.parse_args()

    exemplos = carregar_csv(args.csv) if args.csv else carregar_supabase()
    exemplos = [(l, p) for l, p in exemplos if p in PARTE_IDS]
    classes = sorted({p for _, p in exemplos})
    if len(exemplos) < MINIMO_EXEMPLOS or len(classes) < 2:
        sys.exit(f"Exemplos insuficientes: {len(exemplos)} (mínimo {MINIMO_EXEMPLOS}), partes: {len(classes)}")

    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    vec = TfidfVectorizer(preprocessor=normalizar, token_pattern=r"(?u)\b\w\w+\b")
    X = vec.fit_transform([l for l, _ in exemplos])
    clf = LogisticRegression(max_iter=1000)
    clf.fit(X, [p for _, p in exemplos])

    dados = {
        "vocab": vec.vocabulary_,
        "idf": vec.idf_.tolist(),
        "classes": clf.classes_.tolist(),
        "coef": clf.coef_.tolist(),
        "intercept": clf.intercept_.tolist(),
    }
    destino = RAIZ / "model" / "modelo_partes.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    print(f"Modelo gravado em {destino} com {len(exemplos)} exemplos.")


if __name__ == "__main__":
    main()
