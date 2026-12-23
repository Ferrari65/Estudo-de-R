"""Junta a previsão da safra atual aos polígonos, para abrir no ArcGIS ou QGIS.

Uso: python python/06_mapa_prioridade.py [--publico]   (depois do script R 05)
"""
import geopandas as gpd
import pandas as pd

import config as c

c.preparar_pastas()
arquivo = c.RESULTADOS / "previsao_safra_atual.csv"
if not arquivo.exists():
    raise SystemExit("Não há previsão: o mapa só existe quando a base tem talhões "
                     "ainda não colhidos e o script R 05 já rodou.")
previsao = pd.read_csv(arquivo, dtype={"talhao": str})
if previsao.empty:
    raise SystemExit("Não há previsões para mapear.")
talhoes = gpd.read_file(c.TALHOES)[["talhao", "geometry"]]
talhoes["talhao"] = talhoes["talhao"].astype(str)
mapa = talhoes.merge(previsao, on="talhao", how="inner")
destino = c.RESULTADOS / "mapa_prioridade.gpkg"
mapa.to_file(destino, driver="GPKG")
print(f"{len(mapa)} talhões gravados em {destino}")
