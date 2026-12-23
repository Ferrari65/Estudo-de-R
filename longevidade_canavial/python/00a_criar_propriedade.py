"""Cria uma propriedade fictícia sobre uma área real de cana.

Os talhões são quadrados desenhados em cima de cana mapeada pelo MapBiomas
(classe 20). Eles NÃO representam divisas nem donos reais.

Para usar outro lugar, mude FICTICIO_CENTRO no config.py ou coloque seus
polígonos em dados/ficticio/propriedade.gpkg (cada polígono vira um talhão).

Uso: python python/00a_criar_propriedade.py --ficticio
"""
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import box

import config as c

CLASSE_CANA = 20


def fracao_cana(quadros):
    """Fração de cana em cada quadro, lendo só o recorte do mapa pela internet."""
    geo = quadros.to_crs(4326)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(c.MAPA_CANA) as mapa:
            janela = from_bounds(*geo.total_bounds, transform=mapa.transform)
            janela = janela.round_offsets().round_lengths()
            classes = mapa.read(1, window=janela)
            transformacao = mapa.window_transform(janela)
    fracoes = []
    for geometria in geo.geometry:
        dentro = geometry_mask([geometria], classes.shape, transformacao, invert=True)
        fracoes.append((classes[dentro] == CLASSE_CANA).mean() if dentro.any() else 0)
    return np.array(fracoes)


def main():
    if c.MODO != "ficticio":
        raise SystemExit("Rode com --ficticio.")
    c.preparar_pastas()
    propria = c.DADOS / "propriedade.gpkg"
    if propria.exists():
        quadros = gpd.read_file(propria)[["geometry"]].to_crs(c.EPSG_METRICO)
        print("Usando os polígonos de propriedade.gpkg.")
    else:
        lat, lon = c.FICTICIO_CENTRO
        centro = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=4326)
        centro = centro.to_crs(c.EPSG_METRICO).iloc[0]
        lado, n = c.FICTICIO_LADO_M, c.FICTICIO_RAIO_M // c.FICTICIO_LADO_M
        quadros = gpd.GeoDataFrame(geometry=[
            box(centro.x + i * lado, centro.y + j * lado,
                centro.x + (i + 1) * lado, centro.y + (j + 1) * lado)
            for i in range(-n, n) for j in range(-n, n)], crs=c.EPSG_METRICO)
        try:
            quadros = quadros[fracao_cana(quadros) >= 0.95]
            print(f"{len(quadros)} quadros com pelo menos 95% de cana.")
        except rasterio.errors.RasterioError as erro:
            print(f"Não consegui ler o mapa de cana ({erro}). Vou usar todos os "
                  "quadros; o script 00b descarta os que não se comportam como cana.")
        if quadros.empty:
            raise SystemExit("Sem cana neste ponto. Mude FICTICIO_CENTRO no config.py.")
        distancia = quadros.centroid.distance(centro)
        quadros = quadros.loc[distancia.sort_values().index[:c.FICTICIO_TALHOES]]
    quadros = quadros.reset_index(drop=True)
    quadros["talhao"] = [f"F{i + 1:03d}" for i in range(len(quadros))]
    quadros[["talhao", "geometry"]].to_file(c.TALHOES, driver="GPKG")
    print(f"{len(quadros)} talhões, {quadros.area.sum() / 10000:.0f} ha.")


if __name__ == "__main__":
    main()
