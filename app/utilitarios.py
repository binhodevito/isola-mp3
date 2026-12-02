# -*- coding: utf-8 -*-
"""Funções utilitárias: localizar ffmpeg, sanitizar nomes, slugs de música."""

import re
import shutil
import unicodedata
from pathlib import Path
from typing import Optional

_CACHE_FFMPEG: dict = {}


def localizar_ffmpeg() -> Optional[str]:
    """Procura o executável ffmpeg.exe: primeiro na pasta de recursos embutida
    (bundle do .exe ou recursos/ do projeto), depois no PATH, depois em locais
    comuns de instalação (ex.: winget). Retorna a pasta que contém
    ffmpeg/ffprobe, ou None se não encontrado."""
    if "pasta" in _CACHE_FFMPEG:
        return _CACHE_FFMPEG["pasta"]

    from .bootstrap import pasta_recursos

    pasta_embutida = pasta_recursos() / "ffmpeg"
    if (pasta_embutida / "ffmpeg.exe").exists():
        _CACHE_FFMPEG["pasta"] = str(pasta_embutida)
        return str(pasta_embutida)

    caminho = shutil.which("ffmpeg")
    if caminho:
        pasta = str(Path(caminho).resolve().parent)
        _CACHE_FFMPEG["pasta"] = pasta
        return pasta

    # Locais comuns de instalação via winget no Windows
    import os

    candidatos = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
    ]
    for base in candidatos:
        if not base.exists():
            continue
        for item in base.glob("*FFmpeg*/**/bin/ffmpeg.exe"):
            pasta = str(item.resolve().parent)
            _CACHE_FFMPEG["pasta"] = pasta
            return pasta

    _CACHE_FFMPEG["pasta"] = None
    return None


def ffmpeg_disponivel() -> bool:
    return localizar_ffmpeg() is not None


def caminho_executavel(nome: str) -> Optional[str]:
    """Retorna o caminho completo para 'ffmpeg' ou 'ffprobe', usando a pasta localizada."""
    pasta = localizar_ffmpeg()
    if pasta is None:
        return shutil.which(nome)
    exe = Path(pasta) / f"{nome}.exe"
    return str(exe) if exe.exists() else shutil.which(nome)


def slug_musica(nome_arquivo: str) -> str:
    """Converte o nome do arquivo original em um slug seguro para nome de pasta,
    mantendo legibilidade (sem acentos, só letras/números/hífen/underscore)."""
    nome_sem_ext = Path(nome_arquivo).stem
    nfkd = unicodedata.normalize("NFKD", nome_sem_ext)
    sem_acento = "".join(c for c in nfkd if not unicodedata.combining(c))
    slug = re.sub(r"[^A-Za-z0-9_\- ]", "", sem_acento).strip()
    slug = re.sub(r"\s+", "-", slug)
    slug = slug.strip("-_") or "musica"
    return slug[:80]
