"""Converte a base pública de cana do nordeste de São Paulo para este estudo.

Fonte: Barbosa et al. (2026), DOI 10.57967/hf/6862, licença CC BY-NC 4.0
(uso não comercial, com citação). Baixe os arquivos no Hugging Face e coloque
em dados/publico/original/:
  - production_environment.csv
  - plots.shp e os arquivos de mesmo nome (.shx, .dbf, .prj, .cpg)

Uso: python python/00_importar_base_publica.py --publico
"""
import geopandas as gpd
import pandas as pd

import config as c

ORIGINAL = c.DADOS / "original"
DISTANCIA_MAX_M = 1000  # entre o centro informado na tabela e o polígono


def achar(nome):
    achados = sorted(ORIGINAL.rglob(nome))
    if not achados:
        raise SystemExit(f"Não encontrei {nome} em {ORIGINAL}")
    return achados[0]


def numero(serie):
    """Aceita ponto ou vírgula decimal."""
    if pd.api.types.is_numeric_dtype(serie):
        return serie
    return pd.to_numeric(serie.astype(str).str.strip().str.replace(",", "."),
                         errors="coerce")


def ler_datas(df, colunas):
    """Escolhe o formato de data que produz mais ciclos de duração plausível."""
    melhor, melhor_nota = None, -1
    for formato in ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"]:
        datas = df[colunas].apply(
            lambda s: pd.to_datetime(s, format=formato, errors="coerce"))
        inicio = datas["last_cut_date"].fillna(datas["planting_date"])
        nota = (datas["harvest_date"] - inicio).dt.days.between(200, 800).sum()
        if nota > melhor_nota:
            melhor, melhor_nota = datas, nota
    if melhor_nota < len(df) / 2:
        raise SystemExit("Não reconheci as datas. Exemplos:\n"
                         f"{df[colunas].head()}")
    return melhor


def main():
    if c.MODO != "publico":
        raise SystemExit("Rode com --publico.")
    c.preparar_pastas()
    df = pd.read_csv(achar("production_environment.csv"), sep=None, engine="python")
    df.columns = [str(x).strip() for x in df.columns]
    precisa = ["reference", "harvest", "property_code", "latitude", "longitude",
               "variety", "soil_type", "cut_number", "planting_date",
               "last_cut_date", "harvest_date", "area", "real_TCH"]
    faltam = [x for x in precisa if x not in df.columns]
    if faltam:
        raise SystemExit(f"Colunas ausentes: {faltam}\nEncontradas: {list(df.columns)}")

    datas = ler_datas(df, ["planting_date", "last_cut_date", "harvest_date"])
    corte = numero(df["cut_number"])
    tch = numero(df["real_TCH"])
    # O artigo descreve real_TCH ora em t/ha, ora em toneladas: conferimos.
    if tch.median() > 250:
        print("real_TCH parece estar em toneladas; dividindo pela área.")
        tch = tch / numero(df["area"])

    historico = pd.DataFrame({
        "talhao": df["reference"].astype(str).str.replace(r"\.0$", "", regex=True),
        "fazenda": df["property_code"], "safra": numero(df["harvest"]),
        "corte": corte, "variedade": df["variety"], "solo": df["soil_type"],
        "data_inicio": datas["planting_date"].where(corte == 1)
                       .fillna(datas["last_cut_date"]),
        "data_colheita": datas["harvest_date"], "tch": tch.round(1),
        "latitude": numero(df["latitude"]), "longitude": numero(df["longitude"]),
    }).drop_duplicates(["talhao", "safra", "corte"])

    # Liga cada código ao polígono mais próximo do centro informado na tabela.
    poligonos = gpd.read_file(achar("plots.shp"))[["geometry"]]
    if poligonos.crs is None:
        poligonos = poligonos.set_crs(4326)
    poligonos = poligonos.to_crs(c.EPSG_METRICO)
    centros = historico.groupby("talhao")[["latitude", "longitude"]].first().reset_index()
    centros = gpd.GeoDataFrame(
        centros[["talhao"]], crs=4326,
        geometry=gpd.points_from_xy(centros["longitude"], centros["latitude"]),
    ).to_crs(c.EPSG_METRICO)
    ligados = gpd.sjoin_nearest(centros, poligonos, max_distance=DISTANCIA_MAX_M,
                                distance_col="distancia").drop_duplicates("talhao")
    if ligados["index_right"].duplicated().any():
        raise SystemExit("Dois talhões caíram no mesmo polígono. Confira no mapa:\n"
                         f"{ligados[['talhao', 'index_right', 'distancia']]}")
    talhoes = gpd.GeoDataFrame({
        "talhao": ligados["talhao"].values,
        "geometry": poligonos.geometry.loc[ligados["index_right"]].values,
    }, crs=c.EPSG_METRICO)

    talhoes.to_file(c.TALHOES, driver="GPKG")
    historico.drop(columns=["latitude", "longitude"]).to_csv(
        c.HISTORICO, index=False, date_format="%Y-%m-%d")
    print(f"{len(historico)} colheitas de {historico['talhao'].nunique()} talhões; "
          f"{len(talhoes)} com polígono.")
    print(f"Safras {historico['safra'].min():.0f} a {historico['safra'].max():.0f}, "
          f"TCH médio {historico['tch'].mean():.1f}.")


if __name__ == "__main__":
    main()
