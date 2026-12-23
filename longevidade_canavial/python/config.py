"""Configurações do estudo. Altere os valores aqui, não nos outros scripts."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# --ficticio: histórico inventado + Sentinel-2 real; --publico: base aberta de
# talhões comerciais; --real: base própria. Sem nenhum, usa os dados simulados.
MODO = "simulado"
for _opcao in ("ficticio", "publico", "real"):
    if f"--{_opcao}" in sys.argv:
        MODO = _opcao
DADOS = RAIZ / "dados" / MODO
RESULTADOS = RAIZ / "resultados" / MODO

HISTORICO = DADOS / "historico.csv"      # uma linha por talhão e safra
TALHOES = DADOS / "talhoes.gpkg"         # polígonos, com a coluna "talhao"
BASE = DADOS / "base.csv"                # gerado pelo script 01
SATELITE = DADOS / "satelite.csv"        # gerado pelo script 02
MODELAGEM = DADOS / "modelagem.csv"      # gerado pelo script 03

EPSG_METRICO = 31983        # SIRGAS 2000 / UTM 23S; confira a zona da sua área
BORDA_M = 15                # recuo interno, para excluir carreadores
DIAS_CORTE = [90, 120, 150] # momentos em que a previsão é testada
MAX_NUVEM_CENA = 70         # % de nuvem da cena inteira
MIN_PIXELS_VALIDOS = 0.80   # fração mínima do talhão sem nuvem

# Propriedade fictícia (--ficticio)
FICTICIO_CENTRO = (-20.48, -47.83)  # latitude, longitude: nordeste de São Paulo
FICTICIO_RAIO_M = 4000              # área de busca em volta do centro
FICTICIO_LADO_M = 300               # talhões de 9 ha
FICTICIO_TALHOES = 40
FICTICIO_INICIO = "2019-01-01"      # período das imagens
FICTICIO_MAX_NUVEM = 40             # menor que o normal, para baixar menos cenas
MAPA_CANA = ("https://storage.googleapis.com/mapbiomas-public/brasil/sentinel/"
             "lclu/coverage/brasil_sentinel_coverage_2022.tif")

CATALOGO = "https://earth-search.aws.element84.com/v1"
COLECAO = "sentinel-2-l2a"


def preparar_pastas():
    DADOS.mkdir(parents=True, exist_ok=True)
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    print(f"Modo: {MODO.upper()}")
