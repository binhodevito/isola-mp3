# -*- coding: utf-8 -*-
"""Soma os stems escolhidos (em float32) para gerar uma mix personalizada,
evitando clipping e preservando o sample rate original."""

import subprocess
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf

from .constantes import NOME_ARQUIVO_STEM
from .utilitarios import caminho_executavel

SUBTYPE_WAV = {16: "PCM_16", 24: "PCM_24"}


class ErroMixagem(Exception):
    pass


def nome_arquivo_mix(stems_incluidos: list[str], todos_stems_modelo: list[str]) -> str:
    """Gera um nome descritivo para a mix a partir dos stems incluídos,
    ex.: 'sem-guitarra', 'so-voz', 'voz+baixo', 'completo'."""
    incluidos_ordenados = [s for s in todos_stems_modelo if s in stems_incluidos]
    excluidos = [s for s in todos_stems_modelo if s not in stems_incluidos]

    if not incluidos_ordenados:
        return "vazio"
    if len(excluidos) == 0:
        return "completo"
    if len(excluidos) == 1 and len(incluidos_ordenados) == len(todos_stems_modelo) - 1:
        return f"sem-{NOME_ARQUIVO_STEM[excluidos[0]]}"
    if len(incluidos_ordenados) == 1:
        return f"so-{NOME_ARQUIVO_STEM[incluidos_ordenados[0]]}"
    return "+".join(NOME_ARQUIVO_STEM[s] for s in incluidos_ordenados)


def gerar_mix(pasta_stems: Path, stems_config: dict, caminho_saida: Path,
              formato: str = "wav", bits_wav: int = 16, qualidade_mp3: int = 192) -> tuple[Path, bool, int]:
    """Soma os stems marcados como incluídos (com ganho em dB) e grava o
    arquivo final. Retorna (caminho_final, foi_normalizado, sample_rate)."""

    soma: Optional[np.ndarray] = None
    sample_rate: Optional[int] = None

    for nome_stem, config in stems_config.items():
        if not config.get("incluir"):
            continue
        caminho_stem = pasta_stems / f"{nome_stem}.wav"
        if not caminho_stem.exists():
            raise ErroMixagem(f"Stem '{nome_stem}' não encontrado em {pasta_stems}.")

        audio, sr = sf.read(str(caminho_stem), dtype="float32", always_2d=True)
        if sample_rate is None:
            sample_rate = sr
        elif sr != sample_rate:
            raise ErroMixagem("Os stems têm sample rates diferentes — não é possível somar.")

        ganho_db = float(config.get("volume_db", 0.0))
        ganho_linear = 10 ** (ganho_db / 20)
        audio = audio * ganho_linear

        if soma is None:
            soma = audio
        else:
            if audio.shape[0] != soma.shape[0]:
                tamanho = min(audio.shape[0], soma.shape[0])
                soma = soma[:tamanho]
                audio = audio[:tamanho]
            soma = soma + audio

    if soma is None or sample_rate is None:
        raise ErroMixagem("Nenhum stem foi selecionado para a mix.")

    pico = float(np.max(np.abs(soma))) if soma.size else 0.0
    normalizado = False
    if pico > 1.0:
        fator = (10 ** (-1 / 20)) / pico
        soma = soma * fator
        normalizado = True

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    if formato == "wav":
        subtype = SUBTYPE_WAV.get(bits_wav, "PCM_16")
        sf.write(str(caminho_saida), soma, sample_rate, subtype=subtype)
    elif formato == "mp3":
        _gravar_mp3(soma, sample_rate, caminho_saida, qualidade_mp3)
    else:
        raise ErroMixagem(f"Formato de saída não suportado: {formato}")

    return caminho_saida, normalizado, sample_rate


def _gravar_mp3(audio: np.ndarray, sample_rate: int, caminho_saida: Path, qualidade_kbps: int) -> None:
    """Grava um WAV temporário em 16 bits e converte para MP3 via ffmpeg
    (evita depender de bibliotecas extras de encoding)."""
    ffmpeg = caminho_executavel("ffmpeg")
    if not ffmpeg:
        raise ErroMixagem(
            "ffmpeg não encontrado. Instale o ffmpeg para exportar em MP3 "
            "(ex.: winget install Gyan.FFmpeg) e reinicie o app."
        )

    caminho_wav_tmp = caminho_saida.with_suffix(".tmp.wav")
    sf.write(str(caminho_wav_tmp), audio, sample_rate, subtype="PCM_16")

    comando = [
        ffmpeg, "-y", "-i", str(caminho_wav_tmp),
        "-c:a", "libmp3lame", "-b:a", f"{qualidade_kbps}k",
        str(caminho_saida),
    ]
    resultado = subprocess.run(comando, capture_output=True, text=True)
    caminho_wav_tmp.unlink(missing_ok=True)

    if resultado.returncode != 0:
        raise ErroMixagem(f"Falha ao converter para MP3: {resultado.stderr[-500:]}")
