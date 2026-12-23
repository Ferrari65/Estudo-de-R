"""Cria dados INVENTADOS para testar o código. Não use os resultados no estudo.

Uso: python python/00_simular_dados.py
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

import config as c

if c.MODO != "simulado":
    raise SystemExit("Este script só cria dados simulados; rode sem --publico ou --real.")

c.preparar_pastas()
rng = np.random.default_rng(42)
SAFRAS = range(2018, 2027)
efeito_safra = {s: rng.normal(0, 6) for s in SAFRAS}
historico, satelite, poligonos = [], [], []

for n in range(80):
    talhao = f"T{n + 1:03d}"
    x, y = 210000 + (n % 10) * 600, 7730000 + (n // 10) * 600
    poligonos.append({"talhao": talhao, "geometry": box(x, y, x + 400, y + 400)})

    solo = rng.choice(["A", "C", "E"])
    corte = int(rng.integers(1, 5))
    variedade = rng.choice(["V1", "V2", "V3"])
    declinio = max(1, rng.normal(6, 2.5))
    inicio = pd.Timestamp(2017, int(rng.integers(4, 11)), 15)

    for safra in SAFRAS:
        colheita = inicio + pd.Timedelta(days=int(rng.normal(365, 12)))
        choque = rng.normal(0, 7)  # parte da queda que só aparece no campo
        tch = (105 + {"A": 8, "C": 0, "E": -10}[solo] - declinio * (corte - 1)
               + efeito_safra[safra] + choque + rng.normal(0, 4))
        vigor = 0.62 + 0.0025 * (tch - 85)
        atual = safra == max(SAFRAS)
        historico.append({
            "talhao": talhao, "fazenda": f"F{n // 16 + 1}", "safra": safra,
            "corte": corte, "variedade": variedade, "solo": solo,
            "data_inicio": inicio.date(),
            "data_colheita": None if atual else colheita.date(),
            "tch": None if atual else round(max(tch, 25), 1)})

        for dia in range(int(rng.integers(3, 8)), 181, 5):
            if rng.random() < 0.45:  # nuvem
                continue
            curva = 1 / (1 + np.exp(-(dia - 75) / 20))
            satelite.append({
                "talhao": talhao, "data": (inicio + pd.Timedelta(days=dia)).date(),
                "ndvi": round(0.18 + (vigor + 0.05) * curva + rng.normal(0, .025), 4),
                "ndre": round(0.10 + (vigor - 0.15) * curva + rng.normal(0, .020), 4),
                "fracao_valida": 1.0})

        inicio, corte = colheita, corte + 1
        if corte > 7 or tch < 55:  # reforma
            corte, variedade = 1, rng.choice(["V1", "V2", "V3"])

pd.DataFrame(historico).to_csv(c.HISTORICO, index=False)
pd.DataFrame(satelite).to_csv(c.SATELITE, index=False)
gpd.GeoDataFrame(poligonos, crs=c.EPSG_METRICO).to_file(c.TALHOES, driver="GPKG")
print(f"{len(historico)} linhas de histórico e {len(satelite)} leituras simuladas.")
