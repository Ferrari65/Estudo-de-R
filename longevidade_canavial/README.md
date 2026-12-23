# Longevidade do canavial

Estudo para prever a queda de produtividade (TCH) dos talhões usando o histórico agrícola e imagens Sentinel-2. Python prepara os dados; R faz a estatística e a previsão.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `python/` | Preparação dos dados, extração do Sentinel-2 e mapa final |
| `R/` | Modelo de deterioração e previsão |
| `dados/simulado/` | Dados inventados, só para testar o código |
| `dados/publico/` | Base pública de talhões comerciais |
| `dados/real/` | Dados próprios, opcional (não vão para o Git) |
| `resultados/` | Tabelas, gráficos e mapa gerados |
| `documento/` | Documento do estudo |

## Instalação

```powershell
cd C:\Users\Yasmin-ferrari\GIT_PROJECT\Estudo-de-R\longevidade_canavial
python -m pip install -r requirements.txt
```

No R:

```r
install.packages(c("lme4", "ranger", "ggplot2"))
```

## 1. Testar com dados simulados

Rode sempre a partir desta pasta. Se `Rscript` não for reconhecido, abra os arquivos no RStudio e use `setwd()` para esta pasta.

```powershell
python python/00_simular_dados.py
python python/01_preparar_base.py
python python/03_montar_variaveis.py
Rscript R/04_deterioracao.R
Rscript R/05_previsao.R
python python/06_mapa_prioridade.py
```

O script 02 é pulado aqui, porque as leituras de satélite já são simuladas. **Os resultados simulados não dizem nada sobre os canaviais reais.**

## 2. Propriedade fictícia com Sentinel-2 real

Não precisa de cadastro nem de dados da empresa. Os talhões são quadrados desenhados sobre uma área real de cana e não representam divisas nem donos reais.

| Real | Inventado |
|---|---|
| Imagens, NDVI e NDRE | Variedade, solo e número do corte |
| Datas de corte, estimadas pela queda do NDVI | TCH |

```powershell
python python/00a_criar_propriedade.py --ficticio
python python/02_extrair_sentinel.py --ficticio
python python/00b_gerar_historico.py --ficticio
python python/01_preparar_base.py --ficticio
python python/03_montar_variaveis.py --ficticio
Rscript R/04_deterioracao.R --ficticio
Rscript R/05_previsao.R --ficticio
python python/06_mapa_prioridade.py --ficticio
```

O TCH fictício é calculado em parte com o vigor real das imagens. O satélite "acertar" aqui é, em parte, consequência dessa fórmula: **serve para aprender o método, não como resultado do estudo.**

Para mudar de lugar, altere `FICTICIO_CENTRO` em `python/config.py`, apague `dados/ficticio` e rode de novo.

### Mapa interativo em HTML

```powershell
python python/07_mapa_html.py --ficticio
```

Gera `resultados/ficticio/mapa.html`, que abre em qualquer navegador (precisa de internet para a imagem de fundo). Pode rodar a qualquer momento: ele usa o que já estiver pronto. Rode de novo no final para incluir TCH e previsão.

## 3. Rodar com a base pública

A base tem 12 talhões comerciais do nordeste de São Paulo, com produtividade, corte, variedade, solo e polígonos (Barbosa et al., 2026). A licença é **CC BY-NC 4.0**: uso não comercial, com citação do DOI 10.57967/hf/6862.

1. Entre em https://huggingface.co/datasets/lafbarbosa/sugarcane_dataset_northeast_sao_paulo_state_brazil, faça login e aceite os termos.
2. Em *Files*, abra `measurements` e baixe `production_environment.csv` e todos os arquivos `plots.*` da pasta `spatial_data`. As imagens não são necessárias.
3. Coloque tudo em `dados/publico/original/`.
4. Rode:

```powershell
python python/00_importar_base_publica.py --publico
python python/01_preparar_base.py --publico
python python/02_extrair_sentinel.py --publico
python python/03_montar_variaveis.py --publico
Rscript R/04_deterioracao.R --publico
Rscript R/05_previsao.R --publico
```

No RStudio, troque `modo <- "simulado"` por `modo <- "publico"` em `R/funcoes.R` e use `source()`.

O script 02 precisa de internet e é o mais demorado. Se parar, rode de novo: ele continua de onde parou. Se mudar o `config.py`, use também `--refazer`. O script 06 (mapa) só funciona se houver talhões ainda não colhidos.

Com 12 talhões, os resultados demonstram o método, mas não valem para outras áreas.

## 4. Outra base (opcional)

Para usar dados próprios, com autorização, coloque `historico.csv` e `talhoes.gpkg` em `dados/real/` e rode os scripts 01 a 06 com `--real`. As colunas do histórico são as mesmas de `dados/simulado/historico.csv`: datas `AAAA-MM-DD`, `corte` 1 para cana-planta, e `data_colheita` e `tch` vazios se ainda não foi colhido.

## Resultados

| Arquivo | O que mostra |
|---|---|
| `deterioracao_talhoes.csv` | t/ha ganhas ou perdidas por corte, em cada talhão |
| `metricas.csv` | Erro com e sem satélite, e acerto dos alertas de queda |
| `previsao_safra_atual.csv` | TCH previsto e prioridade de vistoria |
| `mapa_prioridade.gpkg` | A mesma lista em mapa, para ArcGIS ou QGIS |
