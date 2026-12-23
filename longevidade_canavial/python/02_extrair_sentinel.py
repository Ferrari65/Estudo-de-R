"""Extrai NDVI e NDRE médios por talhão nas imagens Sentinel-2 (nível L2A).

Lê só o recorte de cada talhão, direto da internet, sem baixar a cena inteira.
Cada cena pronta fica salva: se parar no meio, rode de novo e ele continua.

Uso: python python/02_extrair_sentinel.py --ficticio [--refazer]
"""
import sys
import time

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds
from shapely.geometry import shape

import config as c

BANDAS = {"red": "red", "nir": "nir", "re1": "rededge1", "nir08": "nir08"}
CLASSES_BOAS = [4, 5]  # classificação SCL: vegetação e solo exposto
COLUNAS = ["talhao", "data", "ndvi", "ndre", "fracao_valida"]


def deslocamento(props):
    """Desde a versão 04.00, os valores L2A vêm somados de 1000.

    O catálogo informa quando isso já foi corrigido no arquivo.
    """
    if props.get("earthsearch:boa_offset_applied", False):
        return 0
    versao = float(props.get("s2:processing_baseline", 0))
    return -1000 if versao >= 4 else 0


def ler_talhao(fontes, geometria, ajuste):
    """Médias do talhão em uma cena, na grade de 20 m, ou None se houver nuvem."""
    scl = fontes["scl"]
    janela = from_bounds(*geometria.bounds, transform=scl.transform)
    col, lin = int(np.floor(janela.col_off)), int(np.floor(janela.row_off))
    larg = int(np.ceil(janela.col_off + janela.width)) - col
    alt = int(np.ceil(janela.row_off + janela.height)) - lin
    if col < 0 or lin < 0 or col + larg > scl.width or lin + alt > scl.height:
        return None  # talhão cortado pela borda da cena
    janela = Window(col, lin, larg, alt)
    dentro = geometry_mask([geometria], (alt, larg),
                           scl.window_transform(janela), invert=True)
    if not dentro.any():
        return None
    limpo = dentro & np.isin(scl.read(1, window=janela), CLASSES_BOAS)
    fracao = limpo.sum() / dentro.sum()
    if fracao < c.MIN_PIXELS_VALIDOS:
        return None

    limites = scl.window_bounds(janela)
    b = {}
    for nome in BANDAS:
        fonte = fontes[nome]
        dn = fonte.read(1, window=from_bounds(*limites, transform=fonte.transform),
                        out_shape=(alt, larg), resampling=Resampling.average)
        valor = dn.astype("float32") + ajuste
        b[nome] = np.where((dn > 0) & (valor > 0), valor, np.nan)

    ndvi = (b["nir"] - b["red"]) / (b["nir"] + b["red"])
    ndre = (b["nir08"] - b["re1"]) / (b["nir08"] + b["re1"])
    bons = limpo & np.isfinite(ndvi) & np.isfinite(ndre)
    if bons.sum() / dentro.sum() < c.MIN_PIXELS_VALIDOS:
        return None
    return {"ndvi": float(ndvi[bons].mean()), "ndre": float(ndre[bons].mean()),
            "fracao_valida": float(bons.sum() / dentro.sum())}


def processar_cena(enderecos, props, data, talhoes):
    """Lê todos os talhões de interesse em uma cena."""
    ajuste, linhas, fontes = deslocamento(props), [], {}
    try:
        for nome, url in enderecos.items():
            fontes[nome] = rasterio.open(url)
        projetados = talhoes.to_crs(fontes["scl"].crs)
        for talhao, geometria in zip(projetados["talhao"], projetados.geometry):
            medida = ler_talhao(fontes, geometria, ajuste)
            if medida:
                linhas.append({"talhao": talhao, "data": data, **medida})
    finally:
        for fonte in fontes.values():
            fonte.close()
    return pd.DataFrame(linhas, columns=COLUNAS)


def talhoes_ativos(base, data):
    """Talhões que, nesta data, estão dentro da janela de estudo após o corte."""
    dias = (pd.Timestamp(data) - base["data_inicio"]).dt.days
    return set(base.loc[dias.between(0, max(c.DIAS_CORTE)), "talhao"])


def main():
    if c.MODO == "simulado":
        raise SystemExit("No modo simulado, as leituras já vêm do script 00. "
                         "Para buscar imagens, use --ficticio ou --publico.")
    from pystac_client import Client

    c.preparar_pastas()
    ficticio = c.MODO == "ficticio"
    talhoes = gpd.read_file(c.TALHOES)[["talhao", "geometry"]]
    talhoes["talhao"] = talhoes["talhao"].astype(str)
    talhoes = talhoes.to_crs(c.EPSG_METRICO)
    if ficticio:
        # Ainda não há datas de corte: elas serão estimadas pela série completa.
        inicio, fim = pd.Timestamp(c.FICTICIO_INICIO), pd.Timestamp.today()
        max_nuvem = c.FICTICIO_MAX_NUVEM
    else:
        base = pd.read_csv(c.BASE, dtype={"talhao": str}, parse_dates=["data_inicio"])
        talhoes = talhoes[talhoes["talhao"].isin(base["talhao"])]
        inicio = base["data_inicio"].min()
        fim = min(base["data_inicio"].max() + pd.Timedelta(days=max(c.DIAS_CORTE)),
                  pd.Timestamp.today())
        max_nuvem = c.MAX_NUVEM_CENA
    talhoes["geometry"] = talhoes.buffer(-c.BORDA_M)
    talhoes = talhoes[~talhoes.is_empty]
    geo = talhoes.to_crs(4326)

    busca = Client.open(c.CATALOGO).search(
        collections=[c.COLECAO], bbox=[float(v) for v in geo.total_bounds],
        datetime=f"{inicio:%Y-%m-%d}/{fim:%Y-%m-%d}",
        query={"eo:cloud_cover": {"lt": max_nuvem}})

    pasta = c.DADOS / "cenas"
    pasta.mkdir(exist_ok=True)
    usadas, falhas = [], []
    opcoes = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                  GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2")
    with rasterio.Env(**opcoes):
        for item in busca.items():
            data = item.datetime.date()
            ativos = (set(geo["talhao"]) if ficticio
                      else talhoes_ativos(base, data))
            cobertos = geo.within(shape(item.geometry)) & geo["talhao"].isin(ativos)
            if not cobertos.any():
                continue
            arquivo = pasta / f"{item.id}.csv"
            if not arquivo.exists() or "--refazer" in sys.argv:
                enderecos = {n: item.assets[a].href for n, a in BANDAS.items()}
                enderecos["scl"] = item.assets["scl"].href
                try:
                    tabela = processar_cena(enderecos, item.properties, data,
                                            talhoes.loc[cobertos])
                except rasterio.errors.RasterioError as erro:
                    falhas.append(item.id)
                    print(f"Falhou {item.id}: {erro}")
                    time.sleep(2)
                    continue
                tabela.to_csv(arquivo, index=False)
                print(f"{item.id}: {len(tabela)} talhões")
            usadas.append(arquivo)

    if not usadas:
        raise SystemExit("Nenhuma cena encontrada. Confira datas e polígonos.")
    juntas = pd.concat([pd.read_csv(a, dtype={"talhao": str}) for a in usadas])
    # Cenas vizinhas se sobrepõem: fica a leitura mais limpa de cada dia.
    juntas = (juntas.sort_values("fracao_valida", ascending=False)
              .drop_duplicates(["talhao", "data"]).sort_values(["talhao", "data"]))
    juntas.to_csv(c.SATELITE, index=False)
    print(f"{len(juntas)} leituras em {len(usadas)} cenas.")
    if falhas:
        print(f"ATENÇÃO: {len(falhas)} cenas falharam; rode de novo para completar.")


if __name__ == "__main__":
    main()
