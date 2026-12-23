"""Transforma as leituras do satélite em variáveis por talhão e safra.

Para simular uma previsão de verdade, a variável de N dias usa somente as
imagens obtidas até o dia N após o corte.

Uso: python python/03_montar_variaveis.py [--publico]
"""
import numpy as np
import pandas as pd

import config as c


def resumir(leituras, limite):
    """Média ponderada pelo tempo e máximo de cada índice até o dia limite."""
    ate = leituras[leituras["dia"] <= limite].sort_values("dia")
    # Exige ao menos 3 imagens e uma delas nos últimos 30 dias da janela.
    if len(ate) < 3 or ate["dia"].iloc[-1] < limite - 30:
        return {}
    dias = ate["dia"].to_numpy(float)
    saida = {}
    for indice in ["ndvi", "ndre"]:
        v = ate[indice].to_numpy(float)
        area = np.sum((v[1:] + v[:-1]) / 2 * np.diff(dias))
        saida[f"{indice}_media_{limite}"] = area / (dias[-1] - dias[0])
        saida[f"{indice}_max_{limite}"] = v.max()
    return saida


def main():
    c.preparar_pastas()
    base = pd.read_csv(c.BASE, dtype={"talhao": str}, parse_dates=["data_inicio"])
    sat = pd.read_csv(c.SATELITE, dtype={"talhao": str}, parse_dates=["data"])
    por_talhao = dict(tuple(sat.groupby("talhao")))

    linhas = []
    for ciclo in base.itertuples():
        leituras = por_talhao.get(ciclo.talhao)
        medidas = {}
        if leituras is not None:
            leituras = leituras.assign(
                dia=(leituras["data"] - ciclo.data_inicio).dt.days)
            leituras = leituras[leituras["dia"] >= 0]
            for limite in c.DIAS_CORTE:
                medidas.update(resumir(leituras, limite))
        linhas.append(medidas)

    colunas = [f"{i}_{m}_{d}" for d in c.DIAS_CORTE
               for i in ["ndvi", "ndre"] for m in ["media", "max"]]
    variaveis = pd.DataFrame(linhas, index=base.index).reindex(columns=colunas)
    pd.concat([base, variaveis], axis=1).to_csv(c.MODELAGEM, index=False)
    for d in c.DIAS_CORTE:
        n = variaveis[f"ndre_media_{d}"].notna().sum()
        print(f"{d} dias: {n} de {len(base)} ciclos com imagens suficientes.")


if __name__ == "__main__":
    main()
