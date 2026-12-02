# -*- coding: utf-8 -*-
"""Executa a separação de stems chamando a API do Demucs diretamente no
processo (sem subprocesso), com progresso real via callback nativo e
fallback automático em caso de falta de memória na GPU (tenta segmento
menor e depois CPU). Chamar via subprocesso "python -m demucs" não funciona
quando o app está empacotado como .exe, pois o executável não é um
interpretador Python genérico."""

import threading
from pathlib import Path
from typing import Callable, Optional

from .armazenamento import pasta_stems

# Tentativas em ordem: GPU normal, GPU com segmento menor, CPU.
_TENTATIVAS = [
    {"device": "cuda", "segment": None, "rotulo": "GPU"},
    {"device": "cuda", "segment": 10, "rotulo": "GPU (segmento menor)"},
    {"device": "cpu", "segment": None, "rotulo": "CPU"},
]

_lock_cache = threading.Lock()
_cache_separadores: dict = {}


class ErroSeparacao(Exception):
    pass


def _parece_erro_memoria(exc: Exception) -> bool:
    texto = str(exc).lower()
    return "out of memory" in texto or "cuda error" in texto or "memoryerror" in texto


def _obter_separador(modelo: str, device: str, segment: Optional[int]):
    from demucs.api import Separator

    chave = (modelo, device, segment)
    with _lock_cache:
        if chave not in _cache_separadores:
            _cache_separadores[chave] = Separator(
                model=modelo, device=device, segment=segment, progress=False,
            )
        return _cache_separadores[chave]


def separar_audio(caminho_audio: Path, slug: str, modelo: str,
                   atualizar_progresso: Callable[[float, str], None],
                   gpu_disponivel: bool) -> None:
    """Roda a separação com fallback automático. Lança ErroSeparacao em caso de
    falha definitiva (todas as tentativas falharam)."""
    import torch
    from demucs.api import save_audio

    pasta_destino = pasta_stems(slug, modelo)
    pasta_destino.mkdir(parents=True, exist_ok=True)

    erros = []
    sucesso = False
    separador = None
    stems = None

    for i, tentativa in enumerate(_TENTATIVAS):
        if tentativa["device"] == "cuda" and not gpu_disponivel:
            continue
        if i > 0:
            atualizar_progresso(0, f"Tentando novamente com {tentativa['rotulo']}...")

        def callback(info: dict, rotulo=tentativa["rotulo"]):
            modelos_total = max(info.get("models", 1), 1)
            indice_modelo = info.get("model_idx_in_bag", 0)
            offset = info.get("segment_offset", 0)
            total = max(info.get("audio_length", 1), 1)
            fracao_modelo = min(offset / total, 1.0)
            percentual = (indice_modelo + fracao_modelo) / modelos_total * 100
            atualizar_progresso(percentual, f"Separando áudio ({rotulo})... {percentual:.0f}%")

        try:
            separador = _obter_separador(modelo, tentativa["device"], tentativa["segment"])
            separador.update_parameter(callback=callback)
            _, stems = separador.separate_audio_file(caminho_audio)
            sucesso = True
            break
        except Exception as exc:  # captura OOM e qualquer outra falha de execução
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            erros.append(f"[{tentativa['rotulo']}] {exc}")
            if not _parece_erro_memoria(exc) and tentativa["device"] == "cpu":
                break

    if not sucesso or separador is None or stems is None:
        raise ErroSeparacao(
            "Não foi possível separar o áudio em nenhuma configuração "
            "(GPU e CPU). Detalhes técnicos:\n" + "\n---\n".join(erros)
        )

    for nome, tensor in stems.items():
        caminho = pasta_destino / f"{nome}.wav"
        save_audio(tensor, str(caminho), samplerate=separador.samplerate, bits_per_sample=16)

    atualizar_progresso(100, "Separação concluída.")
