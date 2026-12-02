# -*- mode: python ; coding: utf-8 -*-
"""Spec do PyInstaller para gerar o executável distribuível do Isola.mp3
(separador de stems de áudio). Build em modo 'onedir' (pasta com o .exe +
dependências), pois é mais confiável para pacotes pesados como torch do que
'onefile'.

Para gerar: .\venv_build\Scripts\python.exe -m PyInstaller empacotar.spec --noconfirm
"""

from PyInstaller.utils.hooks import collect_all

datas = [
    ("app/static", "app/static"),
    ("recursos", "recursos"),
]
binaries = []
hiddenimports = []

for pacote in ["torch", "torchaudio", "demucs", "sphn", "soundfile", "safetensors",
               "huggingface_hub", "uvicorn", "fastapi", "starlette", "julius", "einops",
               "webview", "clr_loader", "pythonnet", "bottle"]:
    d, b, h = collect_all(pacote)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["iniciar.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Isola.mp3",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # sem janela de terminal: agora abre direto a janela nativa do app
    disable_windowed_traceback=False,
    argv_emulation=False,
    icon="isola-brand-pack/png/isola.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Isola.mp3",
)
