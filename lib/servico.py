"""Casos de uso: criar, gerar slides, baixar, listar e corrigir folhas.

Cada folha gerada é guardada: a linha em `folhas` e os arquivos no bucket privado
`folhas`. Assim ela pode ser baixada de novo ou reutilizada depois.
"""
import uuid
from datetime import date

from . import liturgia
from .classificador import decidir_parte, modelo_padrao
from . import estrofes
from .docx_folha import gerar_folha_docx
from .pptx_slides import gerar_slides_pptx
from .semelhanca import parecidas
from .texto import limpar_letra, sugerir_titulo

BUCKET = "folhas"
TIPOS = {
    "docx": ("arquivo_docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "pptx": ("arquivo_pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
}


def _data(texto):
    return date.fromisoformat(texto) if texto else None


def preparar_musicas(musicas: list) -> list:
    prontas = []
    for m in musicas:
        titulo = (m.get("titulo") or "").strip()
        letra = (m.get("letra") or "").replace("\r\n", "\n").strip()
        if not titulo or not letra or not estrofes.analisar(letra):
            raise ValueError("Cada música precisa de título e letra")
        parte = m.get("parte")
        if parte:
            if parte not in liturgia.PARTE_IDS:
                raise ValueError(f"Parte inválida: {parte}")
            origem, confianca = "usuario", None
        else:
            parte, origem, confianca = decidir_parte(letra, modelo_padrao())
        prontas.append({"titulo": titulo, "letra": letra, "parte": parte, "origem": origem, "confianca": confianca})
    return liturgia.ordenar(prontas)


def _registrar_treino(db, musicas):
    # Escolha explícita de quem usa vira exemplo de treino do modelo.
    for m in musicas:
        if m["origem"] == "usuario":
            db.inserir("treino_partes", {"letra": m["letra"], "parte": m["parte"]})


def criar_folha(db, igreja, data, tema, musicas):
    prontas = preparar_musicas(musicas)
    fid = str(uuid.uuid4())
    caminho = f"{fid}/folha.docx"
    db.enviar_arquivo(BUCKET, caminho, gerar_folha_docx(igreja, data, tema, prontas), TIPOS["docx"][1])
    linha = db.inserir("folhas", {
        "id": fid,
        "igreja": igreja,
        "data": data.isoformat() if data else None,
        "tema": tema,
        "musicas": prontas,
        "arquivo_docx": caminho,
    })
    _registrar_treino(db, prontas)
    return linha


def obter(db, fid):
    linha = db.buscar_um("folhas", fid)
    if linha is None:
        raise LookupError("Folha não encontrada")
    return linha


def gerar_slides(db, fid):
    linha = obter(db, fid)
    caminho = f"{fid}/slides.pptx"
    dados = gerar_slides_pptx(linha["igreja"], linha["tema"], linha["musicas"])
    db.enviar_arquivo(BUCKET, caminho, dados, TIPOS["pptx"][1])
    return db.atualizar("folhas", fid, {"arquivo_pptx": caminho})


def baixar(db, fid, tipo):
    coluna, media = TIPOS[tipo]
    linha = obter(db, fid)
    caminho = linha.get(coluna)
    if not caminho:
        raise LookupError(f"Arquivo {tipo} ainda não foi gerado")
    return db.baixar_arquivo(BUCKET, caminho), media


def listar(db):
    return db.listar("folhas")


def corrigir_partes(db, fid, correcoes):
    """Aplica correções de parte, guarda cada uma como exemplo de treino e regera a folha."""
    linha = obter(db, fid)
    musicas = linha["musicas"]
    mudou = False
    for c in correcoes:
        if c["parte"] not in liturgia.PARTE_IDS:
            raise ValueError(f"Parte inválida: {c['parte']}")
        if not 0 <= c["indice"] < len(musicas):
            raise ValueError("Índice fora da folha")
        m = musicas[c["indice"]]
        if m["parte"] != c["parte"]:
            db.inserir("treino_partes", {"letra": m["letra"], "parte": c["parte"]})
            m.update(parte=c["parte"], origem="usuario", confianca=None)
            mudou = True
    if not mudou:
        return linha
    musicas = liturgia.ordenar(musicas)
    db.enviar_arquivo(
        BUCKET,
        linha["arquivo_docx"],
        gerar_folha_docx(linha["igreja"], _data(linha["data"]), linha["tema"], musicas),
        TIPOS["docx"][1],
    )
    # O slide antigo deixa de valer: a parte mudou. Quem quiser gera de novo.
    return db.atualizar("folhas", fid, {"musicas": musicas, "arquivo_pptx": None})


def musicas_salvas(db):
    """Todas as músicas já guardadas em folhas (para reconhecer as parecidas)."""
    musicas = []
    for linha in db.listar_colunas("folhas", "musicas"):
        musicas.extend(linha.get("musicas") or [])
    return musicas


def analisar_letra(db, texto):
    """Limpa o texto, sugere um título e lista músicas parecidas já salvas."""
    limpo = limpar_letra(texto)
    if not limpo:
        raise ValueError("O texto está vazio")
    return {
        "texto": limpo,
        "titulo_sugerido": sugerir_titulo(limpo),
        "parecidas": parecidas(limpo, musicas_salvas(db)),
    }
