"""Confere o histórico e os polígonos e monta a base do estudo.

Uso: python python/01_preparar_base.py [--publico]
"""
import geopandas as gpd
import pandas as pd

import config as c

COLUNAS = ["talhao", "fazenda", "safra", "corte", "variedade", "solo",
           "data_inicio", "data_colheita", "tch"]


def validar(df, talhoes):
    """Devolve a lista de problemas que impedem o estudo."""
    problemas = []
    repetidos = df.duplicated(["talhao", "safra"]).sum()
    if repetidos:
        problemas.append(f"{repetidos} linhas repetidas de talhão + safra")
    essenciais = ["talhao", "safra", "corte", "data_inicio"]
    for coluna in essenciais:
        if df[coluna].isna().any():
            problemas.append(f"{df[coluna].isna().sum()} linhas sem '{coluna}'")
    invertidas = (df["data_colheita"] <= df["data_inicio"]).sum()
    if invertidas:
        problemas.append(f"{invertidas} linhas com colheita antes do início do ciclo")
    fora = ((df["tch"] <= 0) | (df["tch"] > 250)).sum()
    if fora:
        problemas.append(f"{fora} valores de TCH fora de 0 a 250")
    if talhoes["talhao"].duplicated().any():
        problemas.append("há talhões repetidos no arquivo de polígonos")
    return problemas


def adicionar_tch_anterior(df):
    """TCH da safra anterior, só quando é continuação do mesmo canavial."""
    df = df.sort_values(["talhao", "safra"]).copy()
    anterior = df.groupby("talhao")[["safra", "corte", "tch"]].shift(1)
    sequencia = ((df["safra"] - anterior["safra"] == 1)
                 & (df["corte"] - anterior["corte"] == 1))
    df["tch_anterior"] = anterior["tch"].where(sequencia)
    return df


def main():
    c.preparar_pastas()
    df = pd.read_csv(c.HISTORICO, dtype={"talhao": str})
    faltam = [x for x in COLUNAS if x not in df.columns]
    if faltam:
        raise SystemExit(f"Faltam colunas no histórico: {', '.join(faltam)}")
    for coluna in ["data_inicio", "data_colheita"]:
        df[coluna] = pd.to_datetime(df[coluna], format="%Y-%m-%d")

    talhoes = gpd.read_file(c.TALHOES)
    talhoes["talhao"] = talhoes["talhao"].astype(str)

    problemas = validar(df, talhoes)
    if problemas:
        raise SystemExit("Corrija antes de continuar:\n- " + "\n- ".join(problemas))

    sem_mapa = sorted(set(df["talhao"]) - set(talhoes["talhao"]))
    if sem_mapa:
        print(f"Aviso: {len(sem_mapa)} talhões sem polígono: {sem_mapa[:10]}")

    df = adicionar_tch_anterior(df)
    df.to_csv(c.BASE, index=False)
    print(f"{df['talhao'].nunique()} talhões, safras {df['safra'].min()} a "
          f"{df['safra'].max()}, {df['tch'].notna().sum()} colheitas com TCH.")


if __name__ == "__main__":
    main()
