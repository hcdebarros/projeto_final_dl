"""Sorteia as amostras que ainda precisam de rotulagem humana (só nomes de arquivo; nenhuma foto).

1. rotulos/dupla_v2/amostra.csv — 60 fotos NOVAS (15 por lote) para a dupla rotulagem às cegas
   sob o esquema v2 (devolutiva do Lab 2, P1). Ficam de fora as 300 já rotuladas e as 1.200
   conferidas à mão, para a amostra ser independente de tudo que o grupo já viu.
   A semente foi fixada antes de olhar qualquer foto.
2. rotulos/zeros/amostra.csv — todas as fotos cujo registro tem leitura 0 (V4), para transcrever
   o que o display mostra. A página de rotulagem NÃO mostra o valor registrado nem a leitura do modelo.

Uso (na raiz do repositório):  python ferramentas/amostrar_novas.py --dados <DADOS>
"""

import argparse
import random
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import dados as D  # noqa: E402

SEMENTE = 2026
POR_LOTE = 15


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, required=True)
    a = ap.parse_args()
    raiz = Path(__file__).resolve().parents[1]

    ja_vistas = set(pd.read_csv(raiz / "rotulos" / "rotulos.csv").nome_arquivo) | set(D.conferencias(a.dados).foto)
    rng = random.Random(SEMENTE)
    linhas = []
    for lote in sorted(D.LOTE_PARA_CONJUNTO):
        candidatas = [f for f in D.fotos_do_lote(a.dados, lote) if f not in ja_vistas]
        linhas += [{"nome_arquivo": f, "lote": lote} for f in sorted(rng.sample(candidatas, POR_LOTE))]
    destino = raiz / "rotulos" / "dupla_v2"
    destino.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(linhas).to_csv(destino / "amostra.csv", index=False)
    print(f"dupla_v2: {len(linhas)} fotos ({POR_LOTE} por lote) -> {destino / 'amostra.csv'}")

    reg = D.registros(a.dados)
    zeros = reg[(reg.posicao == "0") & (reg.foto != "")].drop_duplicates("foto")
    existentes = {f for lote in D.LOTE_PARA_CONJUNTO for f in D.fotos_do_lote(a.dados, lote)}
    zeros = zeros[zeros.foto.isin(existentes)]
    destino = raiz / "rotulos" / "zeros"
    destino.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"nome_arquivo": zeros.foto, "lote": zeros.foto.map(D.lote_da_foto)}) \
        .sort_values("nome_arquivo").to_csv(destino / "amostra.csv", index=False)
    print(f"zeros: {len(zeros)} fotos com leitura registrada 0 -> {destino / 'amostra.csv'}")


if __name__ == "__main__":
    main()
