# -*- coding: utf-8 -*-
"""Inicia o servidor local numa janela de aplicativo nativa (não no
navegador) usando pywebview, que usa o WebView2 já presente no Windows."""

import sys
import threading
import urllib.request
from datetime import datetime

from app.constantes import RAIZ


class _SaidaDuplicada:
    """Espelha tudo que seria impresso no terminal também para um arquivo de
    log, para que problemas possam ser reportados (ex.: em issues do GitHub)
    mesmo depois que a pessoa fechar a janela do terminal (ou quando não há
    terminal nenhum: no .exe empacotado em modo "windowed", sys.__stdout__ e
    sys.__stderr__ são None, então filtramos esses casos)."""

    def __init__(self, *destinos):
        self._destinos = [d for d in destinos if d is not None]

    def write(self, dados):
        for destino in self._destinos:
            try:
                destino.write(dados)
            except Exception:
                pass

    def flush(self):
        for destino in self._destinos:
            try:
                destino.flush()
            except Exception:
                pass

    def isatty(self):
        return False

    def __getattr__(self, nome):
        # Delega qualquer outro atributo/método (encoding, fileno...) para o
        # primeiro destino real disponível (ex.: o arquivo de log, quando não
        # há console). Se nenhum destino tiver, deixa o AttributeError subir.
        for destino in self._destinos:
            if hasattr(destino, nome):
                return getattr(destino, nome)
        raise AttributeError(nome)


_arquivo_log = open(RAIZ / "log.txt", "a", encoding="utf-8")
_arquivo_log.write(f"\n=== Sessão iniciada em {datetime.now():%Y-%m-%d %H:%M:%S} ===\n")
sys.stdout = _SaidaDuplicada(sys.__stdout__, _arquivo_log)
sys.stderr = _SaidaDuplicada(sys.__stderr__, _arquivo_log)

from app.bootstrap import preparar_ambiente  # noqa: E402

preparar_ambiente()  # precisa rodar antes de importar uvicorn/torch/demucs

import uvicorn  # noqa: E402
import webview  # noqa: E402

from app.main import app  # noqa: E402

URL = "http://127.0.0.1:8765"


def iniciar_servidor():
    # Passamos o objeto `app` diretamente (em vez da string "app.main:app"):
    # a resolução de import por string do uvicorn não funciona de forma
    # confiável dentro do executável empacotado pelo PyInstaller.
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")


def esperar_servidor_pronto(tentativas: int = 50, intervalo: float = 0.2) -> bool:
    for _ in range(tentativas):
        try:
            urllib.request.urlopen(URL, timeout=1)
            return True
        except Exception:
            threading.Event().wait(intervalo)
    return False


def mostrar_erro_fatal(mensagem: str) -> None:
    """Mostra uma caixa de mensagem nativa do Windows. Necessário porque a
    janela do terminal fica oculta (console=False) — sem isso, um erro antes
    da janela do app abrir passaria em silêncio total."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, mensagem, "Isola.mp3 — erro ao iniciar", 0x10)
    except Exception:
        pass


if __name__ == "__main__":
    try:
        threading.Thread(target=iniciar_servidor, daemon=True).start()
        if not esperar_servidor_pronto():
            raise RuntimeError("O servidor local não respondeu a tempo.")
        webview.create_window("Isola.mp3", URL, width=960, height=840, min_size=(760, 600))
        webview.start()
    except Exception as exc:
        print(f"Erro fatal ao iniciar: {exc}")
        mostrar_erro_fatal(
            f"Não foi possível iniciar o Isola.mp3.\n\n{exc}\n\n"
            "Veja o arquivo log.txt (na mesma pasta do programa) para mais detalhes."
        )
