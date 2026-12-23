"""Gera um histórico agrícola fictício em cima das imagens reais.

REAL: as curvas de NDVI e NDRE e as datas de corte, estimadas pela queda do NDVI.
INVENTADO: variedade, solo, número do corte e TCH.

O TCH fictício é calculado com o vigor real entre 150 e 270 dias após o corte,
mais perda por corte, solo e acaso. Por isso o satélite "acertar" aqui é em
parte consequência da fórmula: serve para estudar o método, não como resultado.

Uso: python python/00b_gerar_historico.py --ficticio   (depois do script 02)
"""
import numpy as np
import pandas as pd

import config as c

VARIEDADES = ["V1", "V2", "V3"]                  # nomes inventados
SOLOS = {"A": 8, "C": 0, "E": -10}               # efeito inventado, em t/ha
MIN_DIAS, MAX_DIAS = 270, 480                    # duração normal de um ciclo


def detectar_cortes(datas, ndvi):
    """Datas em que o NDVI caiu de canavial fechado para solo ou palha."""
    # A mediana de 3 leituras elimina quedas isoladas (sombra ou névoa).
    suave = pd.Series(ndvi).rolling(3, center=True, min_periods=1).median().to_numpy()
    cortes = []
    for i in range(1, len(datas)):
        antes = (datas >= datas[i] - pd.Timedelta(days=120)) & (datas < datas[i])
        if not antes.any():
            continue
        topo = suave[antes].max()
        caiu = topo >= 0.50 and suave[i] <= 0.40 and topo - suave[i] >= 0.20
        if caiu and (not cortes or (datas[i] - cortes[-1]).days >= MIN_DIAS):
            cortes.append(datas[i])
    return cortes


def montar_ciclos(cortes, datas, ndvi, corte_inicial, ultima):
    """Transforma as datas de corte em ciclos; intervalo longo vira reforma."""
    ciclos, corte = [], corte_inicial
    for inicio, fim in zip(cortes, cortes[1:] + [None]):
        duracao = ((fim or ultima) - inicio).days
        reforma = duracao > MAX_DIAS
        if reforma:
            # Plantio aproximado: última leitura de solo exposto bem antes da colheita.
            limite = (fim or ultima) - pd.Timedelta(days=300 if fim else 0)
            solo = datas[(datas > inicio) & (datas <= limite) & (ndvi < 0.30)]
            inicio = solo[-1] if len(solo) else inicio
            corte = 1
        ciclos.append({"corte": corte, "data_inicio": inicio, "data_colheita": fim})
        corte += 1
    return ciclos


def main():
    if c.MODO != "ficticio":
        raise SystemExit("Rode com --ficticio.")
    c.preparar_pastas()
    rng = np.random.default_rng(42)
    sat = pd.read_csv(c.SATELITE, dtype={"talhao": str}, parse_dates=["data"])
    ultima = sat["data"].max()

    linhas, descartados = [], []
    for numero, (talhao, g) in enumerate(sat.sort_values("data").groupby("talhao")):
        datas, ndvi = pd.DatetimeIndex(g["data"]), g["ndvi"].to_numpy()
        cortes = detectar_cortes(datas, ndvi)
        if len(cortes) < 3:
            descartados.append(talhao)
            continue
        solo, variedade = rng.choice(list(SOLOS)), rng.choice(VARIEDADES)
        perda = max(1, rng.normal(5, 2))
        ciclos = montar_ciclos(cortes, datas, ndvi, int(rng.integers(1, 3)), ultima)
        for ciclo in ciclos:
            if ciclo["corte"] == 1:
                variedade = rng.choice(VARIEDADES)
            dia = (g["data"] - ciclo["data_inicio"]).dt.days
            vigor = g.loc[dia.between(150, 270), "ndre"].mean()
            fim = ciclo["data_colheita"]
            linhas.append({
                "talhao": talhao, "fazenda": f"Setor {numero % 4 + 1}",
                "safra": fim.year if fim is not None else None,
                "corte": ciclo["corte"], "variedade": variedade, "solo": solo,
                "data_inicio": ciclo["data_inicio"], "data_colheita": fim,
                "vigor": vigor, "perda": perda, "acaso": rng.normal(0, 5)})

    if not linhas:
        raise SystemExit("Nenhum talhão com ao menos 3 cortes visíveis. Tente outro "
                         "FICTICIO_CENTRO ou um período maior no config.py.")
    df = pd.DataFrame(linhas)
    # Ciclo em andamento: safra seguinte à última colheita do talhão.
    df["safra"] = df["safra"].fillna(df.groupby("talhao")["safra"].shift(1) + 1)
    df["safra"] = df["safra"].astype(int)
    df = df.drop_duplicates(["talhao", "safra"], keep="first")

    z = ((df["vigor"] - df["vigor"].mean()) / df["vigor"].std()).fillna(0).clip(-3, 3)
    tch = (95 + df["solo"].map(SOLOS) - df["perda"] * (df["corte"] - 1)
           + 8 * z + df["acaso"]).clip(25, 160).round(1)
    df["tch"] = tch.where(df["data_colheita"].notna())
    df.drop(columns=["vigor", "perda", "acaso"]).to_csv(
        c.HISTORICO, index=False, date_format="%Y-%m-%d")

    colhidos = df[df["tch"].notna()]
    print(f"{len(colhidos)} colheitas fictícias em {df['talhao'].nunique()} talhões, "
          f"safras {colhidos['safra'].min()} a {colhidos['safra'].max()}.")
    print("Cortes por mês (na região, espera-se concentração de abril a novembro):")
    print(colhidos["data_colheita"].dt.month.value_counts().sort_index().to_string())
    if descartados:
        print(f"Descartados por não parecerem cana: {', '.join(descartados)}")


if __name__ == "__main__":
    main()
