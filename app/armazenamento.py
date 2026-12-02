# -*- coding: utf-8 -*-
"""Organização das pastas de saída: ./saida/<musica>/original.*, stems/<modelo>/, mixes/."""

from pathlib import Path
from typing import Optional

from .constantes import PASTA_SAIDA, STEMS_POR_MODELO, NOME_ARQUIVO_ORIGINAL


def pasta_da_musica(slug: str) -> Path:
    pasta = PASTA_SAIDA / slug
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def pasta_stems(slug: str, modelo: str) -> Path:
    return pasta_da_musica(slug) / "stems" / modelo


def pasta_mixes(slug: str) -> Path:
    pasta = pasta_da_musica(slug) / "mixes"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def caminho_original_existente(slug: str) -> Optional[Path]:
    pasta = pasta_da_musica(slug)
    for arquivo in pasta.glob(f"{NOME_ARQUIVO_ORIGINAL}.*"):
        if arquivo.is_file():
            return arquivo
    return None


def separacao_ja_existe(slug: str, modelo: str) -> bool:
    """Verifica se todos os stems do modelo já foram gerados anteriormente,
    para reaproveitar em vez de processar de novo."""
    pasta = pasta_stems(slug, modelo)
    esperados = STEMS_POR_MODELO.get(modelo, [])
    if not esperados or not pasta.exists():
        return False
    return all((pasta / f"{stem}.wav").exists() for stem in esperados)


def listar_musicas() -> list[dict]:
    """Lista músicas já processadas em ./saida, com os modelos disponíveis."""
    resultado = []
    if not PASTA_SAIDA.exists():
        return resultado
    for pasta in sorted(PASTA_SAIDA.iterdir()):
        if not pasta.is_dir():
            continue
        modelos_disponiveis = []
        pasta_stems_base = pasta / "stems"
        if pasta_stems_base.exists():
            for pasta_modelo in pasta_stems_base.iterdir():
                if pasta_modelo.is_dir() and separacao_ja_existe(pasta.name, pasta_modelo.name):
                    modelos_disponiveis.append(pasta_modelo.name)
        if modelos_disponiveis:
            resultado.append({"musica": pasta.name, "modelos": modelos_disponiveis})
    return resultado
