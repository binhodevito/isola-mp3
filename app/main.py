# -*- coding: utf-8 -*-
"""App local de separação de stems (estilo Moises), 100% offline após o
primeiro download do modelo. FastAPI + HTML/JS simples."""

from .bootstrap import preparar_ambiente

preparar_ambiente()  # precisa rodar antes de importar torch/demucs (mesmo que indiretamente)

import os
import threading
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .armazenamento import (
    caminho_original_existente, listar_musicas, pasta_da_musica,
    pasta_mixes, pasta_stems, separacao_ja_existe,
)
from .constantes import (
    EXTENSOES_PERMITIDAS, MODELOS_INFO, NOME_ARQUIVO_ORIGINAL,
    NOME_EXIBICAO_STEM, PASTA_SAIDA, QUALIDADE_MP3_PADRAO, STEMS_POR_MODELO,
)
from .mixador import ErroMixagem, gerar_mix, nome_arquivo_mix
from .separador import ErroSeparacao, separar_audio
from .utilitarios import ffmpeg_disponivel, slug_musica

app = FastAPI(title="Isola.mp3")

PASTA_STATIC = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(PASTA_STATIC)), name="static")

PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

# --- Controle de jobs de separação (um por vez, por causa da GPU) ----------
_JOBS: dict = {}
_LOCK_JOBS = threading.Lock()
_PROCESSANDO_ATUAL: Optional[str] = None

_GPU_DISPONIVEL: Optional[bool] = None


def gpu_disponivel() -> bool:
    global _GPU_DISPONIVEL
    if _GPU_DISPONIVEL is None:
        try:
            import torch
            _GPU_DISPONIVEL = torch.cuda.is_available()
        except Exception:
            _GPU_DISPONIVEL = False
    return _GPU_DISPONIVEL


def _caminho_dentro_da_saida(caminho_texto: str) -> Path:
    """Valida que o caminho informado está dentro de ./saida (evita acesso a
    arquivos arbitrários do sistema)."""
    caminho = Path(caminho_texto).resolve()
    try:
        caminho.relative_to(PASTA_SAIDA.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Caminho inválido.")
    return caminho


# --- Modelos de requisição --------------------------------------------------

class RequisicaoSepararStem(BaseModel):
    incluir: bool = False
    volume_db: float = 0.0


class RequisicaoSeparar(BaseModel):
    musica: str
    modelo: str


class RequisicaoExportarMix(BaseModel):
    musica: str
    modelo: str
    stems: dict[str, RequisicaoSepararStem]
    formato: str = "mp3"
    bits_wav: int = 16
    qualidade_mp3: int = QUALIDADE_MP3_PADRAO


# --- Rotas básicas -----------------------------------------------------------

@app.get("/")
def pagina_inicial():
    return FileResponse(str(PASTA_STATIC / "index.html"))


@app.get("/api/diagnostico")
def diagnostico():
    return {
        "ffmpeg_disponivel": ffmpeg_disponivel(),
        "gpu_disponivel": gpu_disponivel(),
        "modelos": MODELOS_INFO,
        "stems_por_modelo": STEMS_POR_MODELO,
        "nomes_stems": NOME_EXIBICAO_STEM,
    }


@app.get("/api/musicas")
def api_listar_musicas():
    return {"musicas": listar_musicas()}


# --- Upload -------------------------------------------------------------------

@app.post("/api/upload")
async def upload_audio(arquivo: UploadFile = File(...)):
    nome_original = arquivo.filename or "audio"
    extensao = Path(nome_original).suffix.lower()
    if extensao not in EXTENSOES_PERMITIDAS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato '{extensao}' não suportado. Use: {', '.join(sorted(EXTENSOES_PERMITIDAS))}.",
        )

    slug = slug_musica(nome_original)
    pasta = pasta_da_musica(slug)

    # Se já existe um original com outra extensão, mantém; senão salva este
    existente = caminho_original_existente(slug)
    caminho_destino = pasta / f"{NOME_ARQUIVO_ORIGINAL}{extensao}"

    if existente is None:
        try:
            with open(caminho_destino, "wb") as saida:
                conteudo = await arquivo.read()
                if not conteudo:
                    raise HTTPException(status_code=400, detail="Arquivo vazio ou inválido.")
                saida.write(conteudo)
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar o arquivo: {exc}")
        caminho_salvo = caminho_destino
    else:
        caminho_salvo = existente

    modelos_existentes = [m for m in STEMS_POR_MODELO if separacao_ja_existe(slug, m)]

    return {
        "musica": slug,
        "nome_exibicao": Path(nome_original).stem,
        "ja_tem_original": existente is not None,
        "modelos_ja_separados": modelos_existentes,
    }


# --- Separação -----------------------------------------------------------------

def _job_id(musica: str, modelo: str) -> str:
    return f"{musica}::{modelo}"


def _thread_separacao(musica: str, modelo: str, caminho_audio: Path):
    global _PROCESSANDO_ATUAL
    job_id = _job_id(musica, modelo)

    def atualizar(percentual: float, mensagem: str):
        with _LOCK_JOBS:
            _JOBS[job_id] = {"status": "processando", "percentual": percentual, "mensagem": mensagem}

    try:
        separar_audio(caminho_audio, musica, modelo, atualizar, gpu_disponivel())
        with _LOCK_JOBS:
            _JOBS[job_id] = {"status": "concluido", "percentual": 100, "mensagem": "Separação concluída."}
    except ErroSeparacao as exc:
        with _LOCK_JOBS:
            _JOBS[job_id] = {"status": "erro", "percentual": 0, "mensagem": str(exc)}
    except Exception as exc:  # erro inesperado
        with _LOCK_JOBS:
            _JOBS[job_id] = {"status": "erro", "percentual": 0, "mensagem": f"Erro inesperado: {exc}"}
    finally:
        with _LOCK_JOBS:
            _PROCESSANDO_ATUAL = None


@app.post("/api/separar")
def api_separar(req: RequisicaoSeparar):
    global _PROCESSANDO_ATUAL

    if req.modelo not in STEMS_POR_MODELO:
        raise HTTPException(status_code=400, detail=f"Modelo desconhecido: {req.modelo}")

    if not ffmpeg_disponivel():
        raise HTTPException(
            status_code=500,
            detail="ffmpeg não encontrado no sistema. Instale com 'winget install Gyan.FFmpeg' "
                   "e reinicie o app antes de separar áudios MP3/M4A.",
        )

    caminho_audio = caminho_original_existente(req.musica)
    if caminho_audio is None:
        raise HTTPException(status_code=404, detail="Música não encontrada. Envie o arquivo primeiro.")

    job_id = _job_id(req.musica, req.modelo)

    if separacao_ja_existe(req.musica, req.modelo):
        with _LOCK_JOBS:
            _JOBS[job_id] = {"status": "concluido", "percentual": 100, "mensagem": "Stems já existiam, reaproveitados."}
        return {"job_id": job_id, "reaproveitado": True}

    with _LOCK_JOBS:
        if _PROCESSANDO_ATUAL is not None and _PROCESSANDO_ATUAL != job_id:
            raise HTTPException(
                status_code=409,
                detail="Já existe uma separação em andamento. Aguarde terminar antes de iniciar outra.",
            )
        job_existente = _JOBS.get(job_id)
        if job_existente and job_existente["status"] == "processando":
            return {"job_id": job_id, "reaproveitado": False}

        _PROCESSANDO_ATUAL = job_id
        _JOBS[job_id] = {"status": "processando", "percentual": 0, "mensagem": "Iniciando..."}

    thread = threading.Thread(target=_thread_separacao, args=(req.musica, req.modelo, caminho_audio), daemon=True)
    thread.start()

    return {"job_id": job_id, "reaproveitado": False}


@app.get("/api/progresso/{job_id:path}")
def api_progresso(job_id: str):
    with _LOCK_JOBS:
        job = _JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job não encontrado.")
    return job


# --- Stems e áudio ---------------------------------------------------------------

@app.get("/api/stems/{musica}/{modelo}")
def api_stems(musica: str, modelo: str):
    if modelo not in STEMS_POR_MODELO:
        raise HTTPException(status_code=400, detail=f"Modelo desconhecido: {modelo}")
    if not separacao_ja_existe(musica, modelo):
        raise HTTPException(status_code=404, detail="Esses stems ainda não foram gerados.")

    stems = []
    for nome in STEMS_POR_MODELO[modelo]:
        stems.append({
            "nome": nome,
            "nome_exibicao": NOME_EXIBICAO_STEM[nome],
            "url": f"/api/audio/{musica}/{modelo}/{nome}",
        })
    return {"stems": stems, "pasta": str(pasta_stems(musica, modelo))}


@app.get("/api/audio/{musica}/{modelo}/{stem}")
def api_audio(musica: str, modelo: str, stem: str):
    caminho = pasta_stems(musica, modelo) / f"{stem}.wav"
    if not caminho.exists():
        raise HTTPException(status_code=404, detail="Stem não encontrado.")
    return FileResponse(str(caminho), media_type="audio/wav")


# --- Exportar mix ------------------------------------------------------------------

@app.post("/api/exportar-mix")
def api_exportar_mix(req: RequisicaoExportarMix):
    if req.modelo not in STEMS_POR_MODELO:
        raise HTTPException(status_code=400, detail=f"Modelo desconhecido: {req.modelo}")
    if req.formato not in ("wav", "mp3"):
        raise HTTPException(status_code=400, detail="Formato deve ser 'wav' ou 'mp3'.")
    if req.formato == "mp3" and not ffmpeg_disponivel():
        raise HTTPException(status_code=500, detail="ffmpeg não encontrado — necessário para exportar em MP3.")

    todos_stems = STEMS_POR_MODELO[req.modelo]
    incluidos = [n for n, c in req.stems.items() if c.incluir and n in todos_stems]
    if not incluidos:
        raise HTTPException(
            status_code=400,
            detail="Selecione ao menos um stem para gerar a mix. Nenhum stem foi marcado.",
        )

    pasta_origem = pasta_stems(req.musica, req.modelo)
    if not separacao_ja_existe(req.musica, req.modelo):
        raise HTTPException(status_code=404, detail="Os stems dessa música/modelo ainda não existem. Separe primeiro.")

    nome_base = nome_arquivo_mix(incluidos, todos_stems)
    extensao = req.formato
    caminho_saida = pasta_mixes(req.musica) / f"{req.musica}_{nome_base}.{extensao}"

    # Evita sobrescrever mixes anteriores com o mesmo nome
    contador = 1
    caminho_final = caminho_saida
    while caminho_final.exists():
        contador += 1
        caminho_final = pasta_mixes(req.musica) / f"{req.musica}_{nome_base}_{contador}.{extensao}"

    stems_config = {nome: {"incluir": cfg.incluir, "volume_db": cfg.volume_db} for nome, cfg in req.stems.items()}

    try:
        caminho_gerado, normalizado, sample_rate = gerar_mix(
            pasta_origem, stems_config, caminho_final,
            formato=req.formato, bits_wav=req.bits_wav, qualidade_mp3=req.qualidade_mp3,
        )
    except ErroMixagem as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "arquivo": str(caminho_gerado),
        "nome_arquivo": caminho_gerado.name,
        "normalizado": normalizado,
        "sample_rate": sample_rate,
        "url_download": f"/api/download?caminho={caminho_gerado}",
        "pasta": str(caminho_gerado.parent),
    }


# --- Utilidades de arquivo (abrir pasta / download) -----------------------------

@app.get("/api/download")
def api_download(caminho: str):
    caminho_validado = _caminho_dentro_da_saida(caminho)
    if not caminho_validado.exists():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return FileResponse(str(caminho_validado), filename=caminho_validado.name)


@app.get("/api/abrir-pasta")
def api_abrir_pasta(caminho: str):
    caminho_validado = _caminho_dentro_da_saida(caminho)
    pasta = caminho_validado if caminho_validado.is_dir() else caminho_validado.parent
    if not pasta.exists():
        raise HTTPException(status_code=404, detail="Pasta não encontrada.")
    try:
        os.startfile(str(pasta))  # noqa: S606 — uso local intencional (Windows)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Não foi possível abrir a pasta: {exc}")
    return {"ok": True}
