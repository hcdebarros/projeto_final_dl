"""Kappa de Cohen e leitura das planilhas de rotulagem (rotulos/)."""

import random
from pathlib import Path

import pandas as pd

CLASSES = ["legivel", "ilegivel", "nao_medidor"]


def _kappa(a: list, b: list, valores) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(v) / n) * (b.count(v) / n) for v in valores)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def kappas(a: list[str], b: list[str]) -> dict:
    """Concordância, kappa por classe (um-contra-todos) e multiclasse."""
    out = {"n": len(a), "concordância": sum(x == y for x, y in zip(a, b)) / len(a)}
    for c in CLASSES:
        out[f"κ {c}"] = _kappa([x == c for x in a], [y == c for y in b], (True, False))
    out["κ multiclasse"] = _kappa(list(a), list(b), CLASSES)
    return out


def ler(arq: Path) -> pd.DataFrame:
    d = pd.read_csv(arq, dtype=str, keep_default_na=False)
    d["rotulo"] = d["rotulo"].str.strip()
    return d[d.rotulo != ""]


def pares_v1(pasta: Path) -> pd.DataFrame:
    """As 300 fotos rotuladas pelos dois rotuladores da v1, lado a lado."""
    a, b = ler(pasta / "rotulos_1.csv"), ler(pasta / "rotulos_2.csv")
    m = a.merge(b, on=["nome_arquivo", "lote"], suffixes=("_a", "_b"))
    m.attrs["nomes"] = (a.rotulador.iloc[0], b.rotulador.iloc[0])
    return m


def subamostra_50(m: pd.DataFrame, semente: int = 42) -> pd.DataFrame:
    """Os 50 duplos exigidos, estratificados por lote (mesmo sorteio do Lab 2)."""
    rng = random.Random(semente)
    lotes = sorted(m.lote.unique())
    escolhidas = []
    for i, lote in enumerate(lotes):
        cand = sorted(m[m.lote == lote].nome_arquivo)
        escolhidas += rng.sample(cand, 50 // len(lotes) + (1 if i < 50 % len(lotes) else 0))
    return m[m.nome_arquivo.isin(escolhidas)]


def dupla_v2(pasta: Path) -> pd.DataFrame | None:
    """Planilhas da nova dupla às cegas (rotulos/dupla_v2/rotulos_*.csv). None se ainda não existem duas."""
    arqs = sorted((pasta / "dupla_v2").glob("rotulos_*.csv"))
    if len(arqs) < 2:
        return None
    a, b = ler(arqs[0]), ler(arqs[1])
    m = a.merge(b, on=["nome_arquivo", "lote"], suffixes=("_a", "_b"))
    m.attrs["nomes"] = (a.rotulador.iloc[0], b.rotulador.iloc[0])
    return m


def normaliza_leitura(s: str) -> str:
    """Leitura sem zeros à esquerda; '000' vira '0'; vazio continua vazio."""
    s = str(s or "").strip()
    return (s.lstrip("0") or "0") if s else ""


def planilhas(pasta: Path) -> dict[str, pd.DataFrame]:
    """Uma planilha por rotulador (rotulos_*.csv da pasta), só as linhas preenchidas."""
    out = {}
    for arq in sorted(pasta.glob("rotulos_*.csv")):
        d = ler(arq)
        if len(d):
            d["leitura"] = d["leitura"].map(normaliza_leitura)
            out[d.rotulador.iloc[0]] = d
    return out


def pares(pasta: Path) -> list[pd.DataFrame]:
    """Todos os pares de rotuladores, nas fotos que os dois rotularam."""
    from itertools import combinations
    p = planilhas(pasta)
    res = []
    for a, b in combinations(sorted(p), 2):
        m = p[a].merge(p[b], on=["nome_arquivo", "lote"], suffixes=("_a", "_b"))
        m.attrs["nomes"] = (a, b)
        res.append(m)
    return res


def consenso(pasta: Path) -> pd.DataFrame:
    """Rótulo por maioria entre os rotuladores de cada foto (empate -> 'empate').

    Colunas: nome_arquivo, lote, n_rotuladores, rotulo, leitura (maioria entre quem marcou legível;
    'empate' se não houver maioria) e unanime (todos deram o mesmo rótulo e a mesma leitura).
    """
    p = planilhas(pasta)
    if not p:
        return pd.DataFrame(columns=["nome_arquivo", "lote", "n_rotuladores", "rotulo", "leitura", "unanime"])
    longo = pd.concat(p.values(), ignore_index=True)
    linhas = []
    for (foto, lote), g in longo.groupby(["nome_arquivo", "lote"]):
        cont = g.rotulo.value_counts()
        rot = cont.index[0] if (len(cont) == 1 or cont.iloc[0] > cont.iloc[1]) else "empate"
        lei = ""
        if rot == "legivel":
            cl = g[g.rotulo == "legivel"].leitura.value_counts()
            lei = cl.index[0] if (len(cl) == 1 or cl.iloc[0] > cl.iloc[1]) else "empate"
        linhas.append({"nome_arquivo": foto, "lote": lote, "n_rotuladores": len(g), "rotulo": rot, "leitura": lei,
                       "unanime": g.rotulo.nunique() == 1 and g.leitura.nunique() == 1})
    return pd.DataFrame(linhas)
