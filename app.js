const $ = (sel) => document.querySelector(sel);
let partes = [];
let folhaAtual = null;

function mensagem(texto, erro = false) {
  const s = $("#status");
  s.textContent = texto;
  s.classList.toggle("erro", erro);
}

async function api(url, opcoes = {}) {
  const r = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });
  const corpo = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = corpo.detail;
    throw new Error(typeof d === "string" ? d : "Algo deu errado. Tente de novo.");
  }
  return corpo;
}

function opcoesDePartes(selecionada = "") {
  const vazio = `<option value="">Detectar automaticamente</option>`;
  return vazio + partes
    .map((p) => `<option value="${p.id}"${p.id === selecionada ? " selected" : ""}>${p.rotulo}</option>`)
    .join("");
}

function novaMusica(dados = {}) {
  const div = document.createElement("div");
  div.className = "musica";
  div.innerHTML = `
    <label>Título <input class="titulo" maxlength="120" autocomplete="off"></label>
    <label>Letra <textarea class="letra" rows="8"></textarea></label>
    <label>Parte da celebração <select class="parte">${opcoesDePartes(dados.parte || "")}</select></label>
    <button type="button" class="secundario remover">Remover música</button>`;
  div.querySelector(".titulo").value = dados.titulo || "";
  div.querySelector(".letra").value = dados.letra || "";
  div.querySelector(".remover").addEventListener("click", () => div.remove());
  $("#musicas").appendChild(div);
}

function lerFormulario() {
  const musicas = [...document.querySelectorAll(".musica")].map((m) => ({
    titulo: m.querySelector(".titulo").value.trim(),
    letra: m.querySelector(".letra").value,
    parte: m.querySelector(".parte").value || null,
  }));
  return {
    igreja: $("#igreja").value.trim() || null,
    data: $("#data").value || null,
    tema: $("#tema").value.trim() || null,
    musicas,
  };
}

function preencherFormulario(folha) {
  $("#igreja").value = folha.igreja || "";
  $("#data").value = folha.data || "";
  $("#tema").value = folha.tema || "";
  $("#musicas").innerHTML = "";
  folha.musicas.forEach((m) => novaMusica(m));
}

function mostrarResultado(folha) {
  folhaAtual = folha;
  $("#resultado").hidden = false;
  const docx = $("#baixar-docx");
  docx.href = `/api/folhas/${folha.id}/arquivo/docx`;
  const pptx = $("#baixar-pptx");
  pptx.hidden = !folha.arquivo_pptx;
  pptx.href = `/api/folhas/${folha.id}/arquivo/pptx`;

  $("#conferencia").innerHTML = folha.musicas
    .map((m, i) => `
      <li>
        <strong>${m.titulo}</strong><br>
        <small>${m.origem === "usuario" ? "escolhida por você" : m.origem === "modelo" ? "sugerida pelo modelo" : m.origem === "palavras-chave" ? "pelas palavras da letra" : "sem parte definida"}</small>
        <select data-indice="${i}" class="parte-corrigida">${opcoesDePartes(m.parte)}</select>
      </li>`)
    .join("");
  $("#resultado").scrollIntoView({ behavior: "smooth" });
}

async function gerarFolha() {
  const corpo = lerFormulario();
  if (!corpo.musicas.length) return mensagem("Adicione pelo menos uma música.", true);
  mensagem("Gerando a folha…");
  try {
    const folha = await api("/api/folhas", { method: "POST", body: JSON.stringify(corpo) });
    mostrarResultado(folha);
    mensagem("Folha gerada e salva.");
    carregarSalvas();
  } catch (e) {
    mensagem(e.message, true);
  }
}

async function gerarSlides() {
  if (!folhaAtual) return;
  mensagem("Gerando os slides…");
  try {
    folhaAtual = await api(`/api/folhas/${folhaAtual.id}/slides`, { method: "POST" });
    mostrarResultado(folhaAtual);
    mensagem("Slides prontos.");
  } catch (e) {
    mensagem(e.message, true);
  }
}

async function salvarCorrecoes() {
  if (!folhaAtual) return;
  const correcoes = [...document.querySelectorAll(".parte-corrigida")]
    .map((s) => ({ indice: Number(s.dataset.indice), parte: s.value }))
    .filter((c) => c.parte && c.parte !== folhaAtual.musicas[c.indice].parte);
  if (!correcoes.length) return mensagem("Nenhuma mudança para salvar.");
  mensagem("Salvando correções…");
  try {
    const folha = await api(`/api/folhas/${folhaAtual.id}/partes`, {
      method: "POST",
      body: JSON.stringify({ correcoes }),
    });
    mostrarResultado(folha);
    mensagem("Correções salvas. A folha foi atualizada; gere os slides de novo se precisar.");
  } catch (e) {
    mensagem(e.message, true);
  }
}

async function carregarSalvas() {
  const lista = $("#salvas");
  try {
    const folhas = await api("/api/folhas");
    lista.innerHTML = folhas.length ? "" : "<li><small>Nenhuma folha salva ainda.</small></li>";
    folhas.forEach((f) => {
      const li = document.createElement("li");
      const texto = document.createElement("span");
      const data = f.data ? new Date(f.data + "T12:00:00").toLocaleDateString("pt-BR") : "sem data";
      texto.innerHTML = `<strong></strong><br><small></small>`;
      texto.querySelector("strong").textContent = f.igreja || "Sem igreja";
      texto.querySelector("small").textContent = [data, f.tema].filter(Boolean).join(" · ");
      const usar = document.createElement("button");
      usar.type = "button";
      usar.className = "secundario";
      usar.textContent = "Usar como base";
      usar.addEventListener("click", async () => {
        try {
          const folha = await api(`/api/folhas/${f.id}`);
          preencherFormulario(folha);
          mostrarResultado(folha);
          mensagem("Formulário preenchido com a folha salva.");
        } catch (e) {
          mensagem(e.message, true);
        }
      });
      li.append(texto, usar);
      lista.appendChild(li);
    });
  } catch (e) {
    lista.innerHTML = `<li><small>${e.message}</small></li>`;
  }
}

async function iniciar() {
  partes = await api("/api/partes");
  novaMusica();
  $("#adicionar").addEventListener("click", () => novaMusica());
  $("#gerar").addEventListener("click", gerarFolha);
  $("#gerar-slides").addEventListener("click", gerarSlides);
  $("#salvar-correcoes").addEventListener("click", salvarCorrecoes);
  carregarSalvas();
}

iniciar().catch((e) => mensagem("Não foi possível carregar a página: " + e.message, true));
