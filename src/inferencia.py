"""Inferência do leitor de dígitos já treinado (modelos/leitor.pt) e utilitários de avaliação.

O leitor foi treinado no repositório do projeto (pipelines/train_recognizer.py, 40 épocas,
melhor época 16). Este repositório não retreina: só carrega os pesos e mede.
"""

import random
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from src.leitor import DisplayDataset, MeterReader, collate


def semear(semente: int) -> None:
    random.seed(semente)
    np.random.seed(semente)
    torch.manual_seed(semente)
    torch.cuda.manual_seed_all(semente)


def carregar_leitor(caminho: Path, dispositivo) -> MeterReader:
    ck = torch.load(caminho, map_location=dispositivo, weights_only=True)
    m = MeterReader()
    m.load_state_dict(ck["model_state_dict"])
    return m.to(dispositivo).eval()


@torch.inference_mode()
def logits_de(modelo, imagens: list, dispositivo, lote: int = 512) -> tuple[torch.Tensor, torch.Tensor]:
    """Logits dos dígitos (N, 6, 10) e logit de ilegível (N,), em float32 na CPU."""
    modelo.eval()
    dl = DataLoader(DisplayDataset(imagens), batch_size=lote, collate_fn=collate)
    L, I = [], []
    for x, _, _, _ in dl:
        a, b = modelo(x.to(dispositivo))
        L.append(a.float().cpu())
        I.append(b.float().cpu())
    return torch.cat(L), torch.cat(I)


def decodificar(logits: torch.Tensor, T: float = 1.0) -> tuple[list[str], np.ndarray]:
    """Leitura sem zeros à esquerda e confiança = menor probabilidade entre as 6 posições."""
    p, d = (logits / T).softmax(-1).max(-1)
    leituras = [str(int("".join(map(str, linha)))) for linha in d.tolist()]
    return leituras, p.min(-1).values.numpy()
