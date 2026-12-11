"""Leitura dos dados do cliente (fora do repositório) e partição por lote.

Tudo aqui lê de DADOS (configurado no topo do notebook):
    DADOS/raw_images/<lote>/<foto>.jpg          fotos originais
    DADOS/display_crops/<lote>/manifest.csv     saída do detector de display (um recorte por foto)
    DADOS/sheets/BaseExtracao_*.csv             registros dos leituristas (CSV do cliente)
    DADOS/review/review*.csv                    conferência manual (leitura vista na foto ou ilegível)

Identificadores são sempre lidos como texto (dtype=str): números de medidor longos
perdem dígitos se virarem float, e zeros à esquerda importam.
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd

LOTES = {
    "treino": ["PSP_EXTRATLEITIMPL_200526_0352", "PSP_EXTRATLEITIMPL_210526_0335"],  # 20/05 + 21/05
    "val": ["PSP_EXTRATLEITIMPL_220526_0408"],                                       # 22/05
    "teste": ["PSP_EXTRATLEITIMPL_030726_0121"],                                     # 03/07
}
LOTE_PARA_CONJUNTO = {lote: conjunto for conjunto, lotes in LOTES.items() for lote in lotes}
SUFIXO = re.compile(r"_\d{3}\.(jpg|jpeg|png)$", re.IGNORECASE)


def id_leitura(nome_foto: str) -> str:
    """Chave da leitura: o nome da foto sem o sufixo _00N (fotos irmãs da mesma leitura)."""
    return SUFIXO.sub("", nome_foto)


def lote_da_foto(nome_foto: str) -> str:
    return nome_foto[:30]  # PSP_EXTRATLEITIMPL_DDMMAA_NNNN


def registros(dados: Path) -> pd.DataFrame:
    """Uma linha por registro dos CSVs do cliente, tudo como texto.

    Colunas: medidor, posicao, nota, foto, lote_csv. `medidores` é a lista dos números
    de medidor do registro: um campo composto "A/B" (troca de medidor) vira [A, B].
    """
    partes = []
    for arq in sorted((dados / "sheets").glob("BaseExtracao_*.csv")):
        d = pd.read_csv(arq, sep=";", dtype=str, keep_default_na=False)
        d.columns = ["medidor", "posicao", "nota", "foto"]
        d["lote_csv"] = arq.stem
        partes.append(d)
    reg = pd.concat(partes, ignore_index=True)
    for c in reg.columns:
        reg[c] = reg[c].str.strip()
    reg.loc[reg.foto.str.upper() == "NA", "foto"] = ""   # o CSV escreve "NA" quando não há foto
    reg["medidores"] = reg["medidor"].map(lambda m: [p.strip() for p in m.split("/") if p.strip()])
    return reg


def fotos_do_lote(dados: Path, lote: str) -> list[str]:
    return sorted(p.name for p in (dados / "raw_images" / lote).glob("*.jpg"))


def mapa_identidade(dados: Path) -> pd.DataFrame:
    """Uma linha por foto dos 4 lotes: lote, conjunto, id da leitura, medidores (lista) e se é órfã.

    Foto órfã = sem registro no CSV (o nome não aparece na coluna 'Foto do medidor').
    Para ela o medidor é DESCONHECIDO (lista vazia), não um valor inventado.
    """
    reg = registros(dados)
    com_foto = reg[reg.foto != ""].drop_duplicates("foto").set_index("foto")
    linhas = []
    for conjunto, lotes in LOTES.items():
        for lote in lotes:
            for foto in fotos_do_lote(dados, lote):
                tem = foto in com_foto.index
                linhas.append({
                    "foto": foto, "lote": lote, "conjunto": conjunto, "id_leitura": id_leitura(foto),
                    "orfa": not tem,
                    "medidores": com_foto.at[foto, "medidores"] if tem else [],
                    "posicao": com_foto.at[foto, "posicao"] if tem else "",
                })
    return pd.DataFrame(linhas)


def auditoria_vazamento(ident: pd.DataFrame) -> pd.DataFrame:
    """Interseções entre conjuntos: leituras e medidores (identificados, decompostos) em comum."""
    pares = [("treino", "val"), ("treino", "teste"), ("val", "teste")]
    linhas = []
    for a, b in pares:
        A, B = ident[ident.conjunto == a], ident[ident.conjunto == b]
        med_a = {m for ms in A.medidores for m in ms}
        med_b = {m for ms in B.medidores for m in ms}
        linhas.append({
            "par": f"{a} × {b}",
            "leituras em comum": len(set(A.id_leitura) & set(B.id_leitura)),
            "medidores em comum": len(med_a & med_b),
            f"fotos órfãs em {a}": int(A.orfa.sum()),
            f"fotos órfãs em {b}": int(B.orfa.sum()),
        })
    return pd.DataFrame(linhas).fillna(0)


def leituras_csv(dados: Path) -> pd.DataFrame:
    """Leitura digitada por foto (foto, leitura). Fora: sem foto, vazia, zero e fotos com leituras conflitantes."""
    reg = registros(dados)
    reg = reg[(reg.foto != "") & reg.posicao.str.fullmatch(r"\d+")]
    reg = reg[reg.posicao.astype(int) != 0]  # zero marca falha do leiturista (EDA), não um valor do display
    conflito = reg.groupby("foto").posicao.nunique()
    reg = reg[reg.foto.isin(conflito[conflito == 1].index)].drop_duplicates("foto")
    return reg.assign(leitura=reg.posicao.astype(int).astype(str))[["foto", "leitura"]]


def conferencias(dados: Path) -> pd.DataFrame:
    """Conferência manual: foto, lote, leitura_humana ('' se ilegível), ilegivel (0/1), origem."""
    partes = []
    for arq in sorted((dados / "review").glob("review*.csv")):
        d = pd.read_csv(arq, dtype=str, keep_default_na=False)
        d["origem"] = arq.stem
        partes.append(d)
    rv = pd.concat(partes, ignore_index=True).rename(columns={"image": "foto", "lot": "lote"})
    rv["ilegivel"] = rv["illegible"].astype(int)
    rv["leitura_humana"] = [
        "" if il else str(int(h)) if h.isdigit() and len(str(int(h))) <= 6 else None
        for h, il in zip(rv.human_reading, rv.ilegivel)
    ]
    descartadas = rv.leitura_humana.isna().sum()
    if descartadas:
        print(f"conferências descartadas (leitura com mais de 6 dígitos ou não numérica): {descartadas}")
    rv = rv[rv.leitura_humana.notna()]
    return rv[["foto", "lote", "leitura_humana", "ilegivel", "origem"]]


def recortes(dados: Path) -> pd.DataFrame:
    """Manifests do detector de display: uma linha por foto, com o caminho do recorte (ou vazio)."""
    partes = []
    for man in sorted((dados / "display_crops").glob("*/manifest.csv")):
        d = pd.read_csv(man, dtype={"image": str, "crop_path": str}, keep_default_na=False)
        d["lote"] = man.parent.name
        partes.append(d)
    m = pd.concat(partes, ignore_index=True).rename(columns={"image": "foto", "status": "status_recorte", "score": "score_deteccao"})
    m["score_deteccao"] = pd.to_numeric(m["score_deteccao"], errors="coerce").fillna(0.0)
    # o manifest guarda o caminho relativo à raiz do projeto original; refaz a partir de DADOS
    m["recorte"] = [
        str(dados / "display_crops" / lote / Path(c.replace("\\", "/")).name) if c else ""
        for c, lote in zip(m.crop_path, m.lote)
    ]
    m["conjunto"] = m.lote.map(LOTE_PARA_CONJUNTO)
    return m[["foto", "lote", "conjunto", "status_recorte", "score_deteccao", "recorte"]]


def bootstrap_ic(valores: np.ndarray, estatistica, n: int = 2000, semente: int = 0) -> tuple[float, float]:
    """Intervalo de 95% por bootstrap (reamostragem das fotos)."""
    rng = np.random.default_rng(semente)
    valores = np.asarray(valores)
    est = [estatistica(valores[rng.integers(0, len(valores), len(valores))]) for _ in range(n)]
    return float(np.nanpercentile(est, 2.5)), float(np.nanpercentile(est, 97.5))
