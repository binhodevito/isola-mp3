// -*- coding: utf-8 -*-
// Lógica do front-end: upload, seleção de modelo, progresso, player sincronizado
// e exportação de mix personalizada.

let diagnostico = null;

// Cores por stem (pacote de identidade visual Isola.mp3)
const CORES_STEM = {
  vocals: "#38BDF8",
  drums: "#F97316",
  bass: "#2DD4BF",
  other: "#A78BFA",
  guitar: "#FF6B4A",
  piano: "#FBBF24",
};

const estado = {
  musica: null,
  nomeExibicao: null,
  modelo: null,
  todosStemsModelo: [],
  pastaStems: null,
};

const audios = {}; // nome -> HTMLAudioElement
let tocando = false;
let nomeAudioMestre = null;
let jobIdAtual = null;
let intervaloProgresso = null;

// --- Utilidades ------------------------------------------------------------

function formatarTempo(segundos) {
  if (!isFinite(segundos)) return "0:00";
  const m = Math.floor(segundos / 60);
  const s = Math.floor(segundos % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

function volumeLinearParaDb(v) {
  if (v <= 0.0001) return -60;
  return 20 * Math.log10(v);
}

function mostrarAviso(tipo, mensagem) {
  const container = document.getElementById("avisos");
  const div = document.createElement("div");
  div.className = `aviso-topo ${tipo}`;
  div.textContent = mensagem;
  container.appendChild(div);
  return div;
}

async function chamarApi(url, opcoes) {
  const resp = await fetch(url, opcoes);
  const dados = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const erro = new Error(dados.detail || `Erro ${resp.status}`);
    erro.status = resp.status;
    throw erro;
  }
  return dados;
}

// --- Tema claro/escuro -------------------------------------------------------

function aplicarTema(tema) {
  const raiz = document.documentElement;
  if (tema === "dark") {
    raiz.setAttribute("data-theme", "dark");
  } else {
    raiz.removeAttribute("data-theme");
  }
  document.getElementById("logo-isola").src = tema === "dark" ? "/static/logo-escuro.svg" : "/static/logo-claro.svg";
  document.getElementById("botao-tema").textContent = tema === "dark" ? "☀️" : "🌙";
  try {
    localStorage.setItem("isola-tema", tema);
  } catch (e) {}
}

function configurarTema() {
  let temaSalvo = "light";
  try {
    temaSalvo = localStorage.getItem("isola-tema") || "light";
  } catch (e) {}
  aplicarTema(temaSalvo);

  document.getElementById("botao-tema").addEventListener("click", () => {
    const atual = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    aplicarTema(atual === "dark" ? "light" : "dark");
  });
}

// --- Diagnóstico inicial ----------------------------------------------------

async function carregarDiagnostico() {
  try {
    diagnostico = await chamarApi("/api/diagnostico");
  } catch (e) {
    mostrarAviso("erro", "Não foi possível conectar ao servidor local.");
    return;
  }
  if (!diagnostico.ffmpeg_disponivel) {
    mostrarAviso(
      "erro",
      "ffmpeg não encontrado. Instale com 'winget install Gyan.FFmpeg' e reinicie o app " +
      "para poder separar/exportar em MP3 e M4A."
    );
  }
}

// --- Upload -------------------------------------------------------------------

function configurarUpload() {
  const zonaDrop = document.getElementById("zona-drop");
  const inputArquivo = document.getElementById("input-arquivo");
  const botaoEscolher = document.getElementById("botao-escolher");

  botaoEscolher.addEventListener("click", () => inputArquivo.click());
  inputArquivo.addEventListener("change", () => {
    if (inputArquivo.files.length) enviarArquivo(inputArquivo.files[0]);
  });

  zonaDrop.addEventListener("dragover", (ev) => {
    ev.preventDefault();
    zonaDrop.classList.add("arrastando");
  });
  zonaDrop.addEventListener("dragleave", () => zonaDrop.classList.remove("arrastando"));
  zonaDrop.addEventListener("drop", (ev) => {
    ev.preventDefault();
    zonaDrop.classList.remove("arrastando");
    if (ev.dataTransfer.files.length) enviarArquivo(ev.dataTransfer.files[0]);
  });
}

async function enviarArquivo(arquivo) {
  const extensoesValidas = [".mp3", ".wav", ".flac", ".m4a"];
  const extensao = "." + arquivo.name.split(".").pop().toLowerCase();
  if (!extensoesValidas.includes(extensao)) {
    mostrarAviso("erro", `Formato "${extensao}" não suportado. Use MP3, WAV, FLAC ou M4A.`);
    return;
  }

  const formData = new FormData();
  formData.append("arquivo", arquivo);

  const infoArquivo = document.getElementById("info-arquivo");
  infoArquivo.classList.remove("escondido");
  infoArquivo.textContent = "Enviando arquivo...";

  try {
    const resp = await chamarApi("/api/upload", { method: "POST", body: formData });
    estado.musica = resp.musica;
    estado.nomeExibicao = resp.nome_exibicao;
    infoArquivo.textContent = `Arquivo: ${resp.nome_exibicao}`;
    renderOpcoesModelo();
    document.getElementById("secao-modelo").classList.remove("escondido");
  } catch (e) {
    infoArquivo.textContent = "";
    mostrarAviso("erro", `Erro ao enviar o arquivo: ${e.message}`);
  }
}

// --- Seleção de modelo ---------------------------------------------------------

function renderOpcoesModelo() {
  const container = document.getElementById("opcoes-modelo");
  container.innerHTML = "";
  const modelos = Object.keys(diagnostico.modelos);

  modelos.forEach((chave, indice) => {
    const info = diagnostico.modelos[chave];
    const div = document.createElement("div");
    div.className = "opcao-modelo" + (indice === 0 ? " selecionada" : "");
    div.dataset.modelo = chave;
    div.innerHTML = `
      <input type="radio" name="modelo" value="${chave}" ${indice === 0 ? "checked" : ""}>
      <div>
        <div class="titulo">${info.titulo}</div>
        <div class="descricao">${info.descricao}</div>
      </div>`;
    div.addEventListener("click", () => {
      document.querySelectorAll(".opcao-modelo").forEach((el) => el.classList.remove("selecionada"));
      div.classList.add("selecionada");
      div.querySelector("input").checked = true;
    });
    container.appendChild(div);
  });
  if (modelos.length) estado.modelo = modelos[0];

  container.addEventListener("change", (ev) => {
    if (ev.target.name === "modelo") estado.modelo = ev.target.value;
  });
}

// --- Separação e progresso -----------------------------------------------------

function configurarBotaoSeparar() {
  document.getElementById("botao-separar").addEventListener("click", iniciarSeparacao);
}

async function iniciarSeparacao() {
  if (!estado.musica || !estado.modelo) return;

  document.getElementById("secao-progresso").classList.remove("escondido");
  document.getElementById("secao-player").classList.add("escondido");
  document.getElementById("secao-mix").classList.add("escondido");
  atualizarBarraProgresso(0, "Iniciando...");

  try {
    const resp = await chamarApi("/api/separar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ musica: estado.musica, modelo: estado.modelo }),
    });
    jobIdAtual = resp.job_id;

    if (resp.reaproveitado) {
      atualizarBarraProgresso(100, "Stems já existiam — reaproveitados.");
      document.getElementById("secao-progresso").classList.add("escondido");
      await carregarStems();
      return;
    }

    intervaloProgresso = setInterval(consultarProgresso, 700);
  } catch (e) {
    document.getElementById("secao-progresso").classList.add("escondido");
    mostrarAviso("erro", `Erro ao iniciar separação: ${e.message}`);
  }
}

async function consultarProgresso() {
  try {
    const resp = await chamarApi(`/api/progresso/${encodeURIComponent(jobIdAtual)}`);
    atualizarBarraProgresso(resp.percentual, resp.mensagem);

    if (resp.status === "concluido") {
      clearInterval(intervaloProgresso);
      document.getElementById("secao-progresso").classList.add("escondido");
      await carregarStems();
    } else if (resp.status === "erro") {
      clearInterval(intervaloProgresso);
      document.getElementById("secao-progresso").classList.add("escondido");
      mostrarAviso("erro", `Falha na separação: ${resp.mensagem}`);
    }
  } catch (e) {
    clearInterval(intervaloProgresso);
    document.getElementById("secao-progresso").classList.add("escondido");
    mostrarAviso("erro", `Erro ao consultar progresso: ${e.message}`);
  }
}

function atualizarBarraProgresso(percentual, mensagem) {
  document.getElementById("barra-progresso").style.width = `${percentual}%`;
  document.getElementById("texto-progresso").textContent = mensagem;
}

// --- Player sincronizado --------------------------------------------------------

async function carregarStems() {
  const resp = await chamarApi(`/api/stems/${estado.musica}/${estado.modelo}`);
  estado.todosStemsModelo = resp.stems.map((s) => s.nome);
  estado.pastaStems = resp.pasta;

  Object.values(audios).forEach((a) => a.pause());
  for (const chave in audios) delete audios[chave];

  const listaStems = document.getElementById("lista-stems");
  listaStems.innerHTML = "";

  resp.stems.forEach((stem, indice) => {
    const audio = new Audio(stem.url);
    audio.preload = "auto";
    audios[stem.nome] = audio;
    if (indice === 0) nomeAudioMestre = stem.nome;

    const linha = document.createElement("div");
    linha.className = "linha-stem";
    linha.dataset.stem = stem.nome;
    linha.style.setProperty("--cor-stem", CORES_STEM[stem.nome] || "");
    linha.innerHTML = `
      <span class="ponto-stem"></span>
      <span class="nome-stem">${stem.nome_exibicao}</span>
      <input type="range" class="slider-volume" min="0" max="100" value="100">
      <button class="botao-mudo">Mudo</button>
      <a class="botao-download" href="${stem.url}" download="${stem.nome}.wav">Baixar</a>
      <span></span>`;
    listaStems.appendChild(linha);

    linha.querySelector(".slider-volume").addEventListener("input", (ev) => {
      audio.volume = ev.target.value / 100;
    });
    const botaoMudo = linha.querySelector(".botao-mudo");
    botaoMudo.addEventListener("click", () => {
      audio.muted = !audio.muted;
      botaoMudo.classList.toggle("ativo", audio.muted);
      botaoMudo.textContent = audio.muted ? "Audível" : "Mudo";
    });
  });

  const audioMestre = audios[nomeAudioMestre];
  audioMestre.addEventListener("loadedmetadata", () => {
    document.getElementById("barra-tempo").max = audioMestre.duration || 0;
    document.getElementById("tempo-total").textContent = formatarTempo(audioMestre.duration);
  });
  audioMestre.addEventListener("timeupdate", () => {
    document.getElementById("barra-tempo").value = audioMestre.currentTime;
    document.getElementById("tempo-atual").textContent = formatarTempo(audioMestre.currentTime);
    Object.entries(audios).forEach(([nome, a]) => {
      if (nome !== nomeAudioMestre && Math.abs(a.currentTime - audioMestre.currentTime) > 0.15) {
        a.currentTime = audioMestre.currentTime;
      }
    });
  });
  audioMestre.addEventListener("ended", pausarTudo);

  document.getElementById("secao-player").classList.remove("escondido");
  renderChecklistMix(resp.stems);
  document.getElementById("secao-mix").classList.remove("escondido");
}

function tocarTudo() {
  tocando = true;
  document.getElementById("botao-tocar").textContent = "⏸ Pausar";
  Object.values(audios).forEach((a) => a.play());
}

function pausarTudo() {
  tocando = false;
  document.getElementById("botao-tocar").textContent = "▶ Tocar";
  Object.values(audios).forEach((a) => a.pause());
}

function configurarControlesPlayer() {
  document.getElementById("botao-tocar").addEventListener("click", () => {
    tocando ? pausarTudo() : tocarTudo();
  });
  document.getElementById("barra-tempo").addEventListener("input", (ev) => {
    const novoTempo = parseFloat(ev.target.value);
    Object.values(audios).forEach((a) => (a.currentTime = novoTempo));
  });
  document.getElementById("botao-abrir-pasta-stems").addEventListener("click", async () => {
    if (!estado.pastaStems) return;
    try {
      await chamarApi(`/api/abrir-pasta?caminho=${encodeURIComponent(estado.pastaStems)}`);
    } catch (e) {
      mostrarAviso("erro", `Não foi possível abrir a pasta: ${e.message}`);
    }
  });
}

// --- Exportar mix ---------------------------------------------------------------

function renderChecklistMix(stems) {
  const container = document.getElementById("lista-checkboxes-mix");
  container.innerHTML = "";

  stems.forEach((stem) => {
    const linha = document.createElement("div");
    linha.className = "linha-checkbox-mix";
    linha.dataset.stem = stem.nome;
    linha.style.setProperty("--cor-stem", CORES_STEM[stem.nome] || "");
    linha.innerHTML = `
      <input type="checkbox" class="check-incluir" checked>
      <span class="ponto-stem"></span>
      <span>${stem.nome_exibicao}</span>
      <input type="range" class="slider-db" min="-24" max="12" value="0" step="1">
      <span class="valor-db">0 dB</span>`;
    container.appendChild(linha);

    linha.querySelector(".slider-db").addEventListener("input", (ev) => {
      linha.querySelector(".valor-db").textContent = `${ev.target.value} dB`;
    });
  });

  const temGuitarra = stems.some((s) => s.nome === "guitar");
  document.querySelector('[data-atalho="sem-guitarra"]').classList.toggle("escondido", !temGuitarra);
}

function definirIncluidos(nomesIncluidos) {
  document.querySelectorAll(".linha-checkbox-mix").forEach((linha) => {
    linha.querySelector(".check-incluir").checked = nomesIncluidos.includes(linha.dataset.stem);
  });
}

function configurarAtalhosMix() {
  document.querySelectorAll("[data-atalho]").forEach((botao) => {
    botao.addEventListener("click", () => {
      const todos = estado.todosStemsModelo;
      switch (botao.dataset.atalho) {
        case "instrumental":
          definirIncluidos(todos.filter((s) => s !== "vocals"));
          break;
        case "sem-guitarra":
          definirIncluidos(todos.filter((s) => s !== "guitar"));
          break;
        case "so-voz":
          definirIncluidos(["vocals"]);
          break;
        case "base-ritmica":
          definirIncluidos(["drums", "bass"]);
          break;
        case "marcar-todos":
          definirIncluidos(todos);
          break;
        case "limpar":
          definirIncluidos([]);
          break;
      }
    });
  });
}

function configurarFormatoExportacao() {
  document.getElementById("select-formato").addEventListener("change", (ev) => {
    const ehMp3 = ev.target.value === "mp3";
    document.getElementById("label-bits").classList.toggle("escondido", ehMp3);
    document.getElementById("label-mp3").classList.toggle("escondido", !ehMp3);
  });
}

function obterConfigManual() {
  const config = {};
  document.querySelectorAll(".linha-checkbox-mix").forEach((linha) => {
    config[linha.dataset.stem] = {
      incluir: linha.querySelector(".check-incluir").checked,
      volume_db: parseFloat(linha.querySelector(".slider-db").value),
    };
  });
  return config;
}

function obterConfigOuvindo() {
  const config = {};
  Object.entries(audios).forEach(([nome, audio]) => {
    config[nome] = {
      incluir: !audio.muted,
      volume_db: volumeLinearParaDb(audio.volume),
    };
  });
  return config;
}

async function exportarMix(stemsConfig) {
  const divResultado = document.getElementById("resultado-mix");
  divResultado.classList.remove("escondido", "erro");

  const algumIncluido = Object.values(stemsConfig).some((c) => c.incluir);
  if (!algumIncluido) {
    divResultado.classList.add("erro");
    divResultado.textContent = "Selecione ao menos um stem antes de exportar a mix.";
    return;
  }

  const formato = document.getElementById("select-formato").value;
  const corpo = {
    musica: estado.musica,
    modelo: estado.modelo,
    stems: stemsConfig,
    formato,
    bits_wav: parseInt(document.getElementById("select-bits").value, 10),
    qualidade_mp3: parseInt(document.getElementById("select-qualidade-mp3").value, 10),
  };

  divResultado.textContent = "Exportando...";

  try {
    const resp = await chamarApi("/api/exportar-mix", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });

    let texto = `Mix gerada: ${resp.nome_arquivo}`;
    if (resp.normalizado) {
      texto += " — o volume foi ligeiramente reduzido para evitar distorção (clipping).";
    }
    divResultado.textContent = texto;

    adicionarItemMixGerada(resp);
  } catch (e) {
    divResultado.classList.add("erro");
    divResultado.textContent = `Erro ao exportar: ${e.message}`;
  }
}

function adicionarItemMixGerada(resp) {
  const lista = document.getElementById("lista-mixes-geradas");
  const item = document.createElement("div");
  item.className = "item-mix";
  item.innerHTML = `
    <span>${resp.nome_arquivo}</span>
    <span>
      <a href="${resp.url_download}">Baixar</a>
      &nbsp;|&nbsp;
      <a href="#" class="link-abrir-pasta">Abrir pasta</a>
    </span>`;
  item.querySelector(".link-abrir-pasta").addEventListener("click", async (ev) => {
    ev.preventDefault();
    await chamarApi(`/api/abrir-pasta?caminho=${encodeURIComponent(resp.pasta)}`);
  });
  lista.prepend(item);
}

function configurarBotoesExportar() {
  document.getElementById("botao-exportar-manual").addEventListener("click", () => {
    exportarMix(obterConfigManual());
  });
  document.getElementById("botao-exportar-ouvindo").addEventListener("click", () => {
    exportarMix(obterConfigOuvindo());
  });
}

// --- Inicialização ---------------------------------------------------------------

window.addEventListener("DOMContentLoaded", () => {
  configurarTema();
  document.getElementById("ano-atual").textContent = new Date().getFullYear();
  carregarDiagnostico();
  configurarUpload();
  configurarBotaoSeparar();
  configurarControlesPlayer();
  configurarAtalhosMix();
  configurarFormatoExportacao();
  configurarBotoesExportar();
});
