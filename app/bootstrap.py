# -*- coding: utf-8 -*-
"""Prepara o ambiente antes de qualquer import pesado (torch/demucs/ffmpeg):
localiza os recursos embutidos (ffmpeg e pesos do modelo Demucs) tanto ao
rodar a partir do código-fonte quanto quando empacotado em .exe pelo
PyInstaller. Precisa ser chamado bem no início do programa."""

import os
import sys
from pathlib import Path


def pasta_recursos() -> Path:
    if getattr(sys, "frozen", False):
        # Dentro do .exe empacotado, os dados embutidos ficam em sys._MEIPASS
        base = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    else:
        base = Path(__file__).resolve().parent.parent
    return base / "recursos"


def preparar_ambiente() -> None:
    recursos = pasta_recursos()

    pasta_ffmpeg = recursos / "ffmpeg"
    if pasta_ffmpeg.exists():
        os.environ["PATH"] = str(pasta_ffmpeg) + os.pathsep + os.environ.get("PATH", "")

    pasta_modelos = recursos / "modelos" / "hub"
    if pasta_modelos.exists():
        os.environ["HF_HUB_CACHE"] = str(pasta_modelos)
        if getattr(sys, "frozen", False):
            # No .exe empacotado, nunca tenta acessar a internet: só usa os
            # pesos já embutidos. Em modo desenvolvimento deixamos o
            # comportamento padrão (pode buscar modelos novos na rede).
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
