# Biblioteca Terra ( Linguagem R)
Biblioteca para manipulação, processamento de analisé de dados geoespaciais.

1. Tipos de dados que a biblioteca manipula
A biblioteca trabalha principalmente com duas estruturas de dados espaciais:

SpatRaster — Dados matriciais

Dados representados por uma matriz de pixels, em que cada pixel armazena um ou mais valores.
Exemplos: ortomosaicos, imagens de satélite, modelos digitais de elevação e mapas de NDVI.

SpatVector — Dados vetoriais

Dados representados por geometrias: pontos, linhas e polígonos.
Exemplos: limites de setores, talhões, curvas de nível, estradas e pontos de levantamento.

# Comandos R

 nrow(variavel (mosaico))
 ncol(mosaico)
 nlyr(mosaico)
 res(mosaico)
 crs(mosaico)
 ext(mosaico)
 
Agora, utilizando os resultados, tente descobrir:
1. Quantas linhas e colunas possui seu ortomosaico?
2. Quantas bandas ele possui?
3. Qual é a quantidade total de pixels?
4. Qual é a resolução espacial em centímetros?
5. Qual é a área representada por um único pixel?
6. Qual é a área total da extensão retangular do raster em hectares?

# Arquivo 01 — R/raster.R
Área de conhecimento: processamento de dados geoespaciais.
Este arquivo será responsável por preparar os dados que serão utilizados nos estudos.

# Arquivo 02 — R/indices_vegetacao.R
Área de conhecimento: sensoriamento remoto.
Este arquivo armazenará exclusivamente as fórmulas matemáticas dos índices de vegetação.
Excess Green (ExG)

# Arquivo 03 — R/estatistica.R
Área de conhecimento: estatística descritiva e teoria das probabilidades.
Este arquivo armazenará os cálculos estatísticos que poderão ser utilizados em diferentes estudos.

# Arquivo 04 — R/segmentacao.R
Área de conhecimento: processamento digital de imagens e classificação não supervisionada.
Aqui ficará o algoritmo matemático de Otsu que desenvolvemos anteriormente.

# Arquivo 05 — R/calculo_areas.R
Área de conhecimento: geometria espacial e análise quantitativa.