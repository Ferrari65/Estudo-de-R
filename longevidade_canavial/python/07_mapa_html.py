"""Gera um mapa interativo em HTML com os talhões, o NDVI mês a mês e o TCH.

Pode rodar a qualquer momento: usa o que já existir. Com o script 02 ainda em
andamento, mostra as cenas prontas; depois dos scripts em R, inclui a previsão.

Uso: python python/07_mapa_html.py --ficticio
"""
import json

import geopandas as gpd
import pandas as pd

import config as c

AVISOS = {
    "ficticio": "Variedade, solo, corte e TCH são fictícios. As imagens Sentinel-2 "
                "são reais. Os talhões não representam propriedades reais.",
    "simulado": "Todos os dados são simulados, apenas para testar o código.",
    "publico": "Dados: Barbosa et al. (2026), CC BY-NC 4.0, DOI 10.57967/hf/6862.",
    "real": "",
}


def ler(caminho, **opcoes):
    if not caminho.exists():
        return None
    return pd.read_csv(caminho, dtype={"talhao": str}, **opcoes)


def ler_satelite():
    """Usa a tabela final ou, se ela ainda não existe, as cenas já prontas."""
    pronto = ler(c.SATELITE)
    if pronto is not None:
        return pronto, False
    partes = [pd.read_csv(a, dtype={"talhao": str})
              for a in sorted((c.DADOS / "cenas").glob("*.csv"))]
    partes = [p for p in partes if len(p)]
    if not partes:
        raise SystemExit("Ainda não há leituras de satélite. Rode o script 02.")
    return pd.concat(partes).drop_duplicates(["talhao", "data"]), True


def limpar(valor, casas=None):
    if pd.isna(valor):
        return None
    return round(float(valor), casas) if casas is not None else str(valor)


def main():
    c.preparar_pastas()
    talhoes = gpd.read_file(c.TALHOES)[["talhao", "geometry"]]
    talhoes["talhao"] = talhoes["talhao"].astype(str)
    talhoes["ha"] = talhoes.to_crs(c.EPSG_METRICO).area / 10000
    talhoes = talhoes.to_crs(4326)

    sat, parcial = ler_satelite()
    sat["mes"] = pd.to_datetime(sat["data"]).dt.strftime("%Y-%m")
    mensal = sat.groupby(["talhao", "mes"])[["ndvi", "ndre"]].median()
    meses = [str(m) for m in pd.period_range(sat["mes"].min(), sat["mes"].max(), freq="M")]

    historico = ler(c.HISTORICO)
    previsao = ler(c.RESULTADOS / "previsao_safra_atual.csv")
    perda = ler(c.RESULTADOS / "deterioracao_talhoes.csv")
    if previsao is not None:
        previsao = previsao.set_index("talhao")
    if perda is not None:
        perda = perda.set_index("talhao")

    lista = []
    for t in talhoes.itertuples():
        item = {"id": t.talhao, "ha": round(t.ha, 1),
                "geo": json.loads(gpd.GeoSeries([t.geometry]).to_json())
                       ["features"][0]["geometry"]}
        serie = mensal.loc[t.talhao] if t.talhao in mensal.index.levels[0] else None
        for indice in ["ndvi", "ndre"]:
            item[indice] = [None] * len(meses) if serie is None else [
                limpar(v, 3) for v in serie[indice].reindex(meses)]
        if historico is not None:
            h = historico[historico["talhao"] == t.talhao].sort_values("safra")
            item["ciclos"] = [{
                "safra": int(r.safra), "corte": int(r.corte),
                "variedade": limpar(r.variedade), "solo": limpar(r.solo),
                "colheita": limpar(r.data_colheita), "tch": limpar(r.tch, 1),
            } for r in h.itertuples()]
        if previsao is not None and t.talhao in previsao.index:
            p = previsao.loc[t.talhao]
            item["previsto"] = limpar(p["tch_previsto"], 1)
            item["variacao"] = limpar(p["variacao_pct"], 1)
            item["prioridade"] = int(p["prioridade"])
        if perda is not None and t.talhao in perda.index:
            item["perda"] = limpar(perda.loc[t.talhao, "variacao_t_ha_por_corte"], 2)
        lista.append(item)

    dados = {"meses": meses, "talhoes": lista, "aviso": AVISOS[c.MODO],
             "parcial": parcial, "leituras": int(len(sat))}
    texto = json.dumps(dados, ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    modelo = (c.RAIZ / "python" / "modelo_mapa.html").read_text(encoding="utf-8")
    destino = c.RESULTADOS / "mapa.html"
    destino.write_text(modelo.replace("__DADOS__", texto), encoding="utf-8")
    print(f"{len(lista)} talhões, {meses[0]} a {meses[-1]}.")
    if parcial:
        print("Mapa PARCIAL: o script 02 ainda não terminou. Rode este de novo depois.")
    print(f"Abra no navegador: {destino}")


if __name__ == "__main__":
    main()
