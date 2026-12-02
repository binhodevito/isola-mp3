# -*- coding: utf-8 -*-
"""Constantes compartilhadas do app: modelos Demucs, stems e nomes de exibição."""

import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # No .exe empacotado, a pasta de saída deve ficar ao lado do executável,
    # não dentro do bundle interno do PyInstaller (_internal).
    RAIZ = Path(sys.executable).resolve().parent
else:
    RAIZ = Path(__file__).resolve().parent.parent

PASTA_SAIDA = RAIZ / "saida"
EXTENSOES_PERMITIDAS = {".mp3", ".wav", ".flac", ".m4a"}

# Stems produzidos por cada modelo do Demucs.
# htdemucs_6s é sempre o modelo padrão, pois inclui guitarra e piano
# (a opção de exportar guitarra separada precisa estar sempre disponível).
STEMS_POR_MODELO = {
    "htdemucs_6s": ["vocals", "drums", "bass", "other", "guitar", "piano"],
    "htdemucs_ft": ["vocals", "drums", "bass", "other"],
}

MODELOS_INFO = {
    "htdemucs_6s": {"titulo": "Padrão (6 stems)", "descricao": "Voz, bateria, baixo, outros, guitarra e piano. Rápido e com boa qualidade."},
    "htdemucs_ft": {"titulo": "Alta qualidade (mais lento)", "descricao": "Modelo fine-tuned, melhor qualidade, processamento mais lento. Não separa guitarra/piano."},
}

# Padrão de qualidade para exportação em MP3 (kbps)
QUALIDADE_MP3_PADRAO = 320

# Nome de exibição (pt-BR) de cada stem
NOME_EXIBICAO_STEM = {
    "vocals": "Voz",
    "drums": "Bateria",
    "bass": "Baixo",
    "other": "Outros",
    "guitar": "Guitarra",
    "piano": "Piano",
}

# Nome usado em nomes de arquivo (sem acento, minúsculo)
NOME_ARQUIVO_STEM = {
    "vocals": "voz",
    "drums": "bateria",
    "bass": "baixo",
    "other": "outros",
    "guitar": "guitarra",
    "piano": "piano",
}

NOME_ARQUIVO_ORIGINAL = "original"
