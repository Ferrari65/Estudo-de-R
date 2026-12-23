
# ==================================================
# ESTUDO 01 - CARACTERIZAÇÃO DA COBERTURA VEGETAL
# ==================================================
#
# Cultura: Cana-de-açúcar
# Sensor: RGB
# Índice: Excess Green (ExG)
# Segmentação: Método de Otsu
#
# Objetivo:
# Caracterizar a distribuição da resposta verde
# e estimar a cobertura verde do ortomosaico.
# ==================================================

library(terra)
library(RColorBrewer)
library(viridis)


# 1. IMPORTAR FUNÇÕES

source("estudo/raster.R")
source("estudo/indices_vegetacao.R")
source("estudo/estatistica.R")
source("estudo/segmentacao.R")
source("estudo/calculo_areas.R")
source("estudo/visualizacao.R")


# 2. CARREGAR DADOS

mosaico <- rast(
    "dados/CP_37_TH_53_orthomosaico.tif"
)

bandas <- extrair_bandas(mosaico)


# 3. CALCULAR ÍNDICE ESPECTRAL

exg <- calcular_exg(
    bandas$red,
    bandas$green,
    bandas$blue
)

exg_valido <- mascarar_transparencia(
    exg,
    bandas$alpha
)


# 4. ESTATÍSTICA DESCRITIVA

estatisticas <- calcular_estatisticas(exg_valido)

frequencia <- calcular_frequencia(exg_valido)

pixels_excluidos <- contar_pixels_excluidos(exg_valido)

print(estatisticas)
print(pixels_excluidos)


# 5. SEGMENTAÇÃO POR OTSU

otsu <- calcular_otsu(frequencia)

limiar <- otsu$limiar

vegetacao <- segmentar_binario(
    exg_valido,
    limiar
)

print(limiar)


# 6. QUANTIFICAÇÃO DA COBERTURA

resultado <- quantificar_classes(vegetacao)

resultado$classe <- ifelse(
    resultado$value == 1,
    "Maior resposta verde",
    "Menor resposta verde"
)

options(scipen = 999)

print(resultado)


# 7. VALIDAÇÃO MATEMÁTICA

validacao <- sum(resultado$count) ==
    sum(frequencia$count)

print(validacao)


# 8. COMPARAÇÃO DAS PALETAS

par(mfrow = c(1, 3))

plotar_indice(exg_valido, "ExG - RdYlGn", "RdYlGn")
plotar_indice(exg_valido, "ExG - YlGn", "YlGn")
plotar_indice(exg_valido, "ExG - Viridis", "Viridis")

par(mfrow = c(1, 1))


# 9. VISUALIZAÇÃO ESTATÍSTICA

plotar_histograma(exg_valido, "ExG")

plotar_otsu(
    otsu$frequencia,
    limiar
)


# 10. COMPARAÇÃO COM O RGB ORIGINAL

par(mfrow = c(1, 2))

plotRGB(
    mosaico,
    r = 1,
    g = 2,
    b = 3,
    scale = 255,
    main = "Ortomosaico original",
    axes = TRUE
)

plotar_segmentacao(vegetacao)

par(mfrow = c(1, 1))
