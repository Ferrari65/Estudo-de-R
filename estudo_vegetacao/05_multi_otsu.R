# ==================================================
# ESTUDO - SEGMENTAÇÃO MULTICLASSE DA VEGETAÇÃO
# ==================================================
# Cultura: Cana-de-açúcar
# Sensor: RGB
# Índice: Excess Green (ExG)
# Método: Multi-Otsu
# ==================================================

library(terra)


# ==================================================
# 1. IMPORTAÇÃO DAS FUNÇÕES
# ==================================================

source("estudo/raster.R")
source("estudo/indices_vegetacao.R")
source("estudo/estatistica.R")
source("estudo/segmentacao.R")
source("estudo/calculo_areas.R")
source("estudo/visualizacao.R")


# ==================================================
# 2. CARREGAMENTO E PREPARAÇÃO DO RASTER
# ==================================================

mosaico <- rast(
    "dados/CP_37_TH_53_orthomosaico.tif"
)

bandas <- extrair_bandas(mosaico)


# ==================================================
# 3. CÁLCULO DO ÍNDICE ESPECTRAL
# ==================================================

exg <- calcular_exg(
    bandas$red,
    bandas$green,
    bandas$blue
)

exg_valido <- mascarar_transparencia(
    exg,
    bandas$alpha
)


# ==================================================
# 4. DISTRIBUIÇÃO ESTATÍSTICA
# ==================================================

frequencia <- calcular_frequencia(exg_valido)

frequencia <- calcular_probabilidades(frequencia)

frequencia <- calcular_probabilidade_acumulada(
    frequencia
)

frequencia <- calcular_media_acumulada(
    frequencia
)

media_global <- calcular_media_global(frequencia)


# ==================================================
# 5. ANÁLISE COMBINATÓRIA
# ==================================================

quantidade_valores <- nrow(frequencia)

quantidade_limiares <- quantidade_valores - 1

quantidade_combinacoes <- choose(
    quantidade_limiares,
    2
)

print(quantidade_valores)
print(quantidade_limiares)
print(quantidade_combinacoes)


# ==================================================
# 6. GERAÇÃO DAS COMBINAÇÕES DE LIMIARES
# ==================================================

limiares_candidatos <- frequencia$value[
    seq_len(quantidade_limiares)
]

combinacoes_limiares <- combn(
    limiares_candidatos,
    2
)

print(dim(combinacoes_limiares))

print(combinacoes_limiares[, 1:10])

# ==================================================
# 7. VARIÂNCIA ENTRE CLASSES DE CADA COMBINAÇÃO
# ==================================================
# Aqui usamos as posições (linhas da tabela) em vez dos
# valores, para buscar P e M de cada par de limiares.

pares <- combn(seq_len(quantidade_limiares), 2)

i <- pares[1, ]
j <- pares[2, ]

P <- frequencia$probabilidade_acumulada
M <- frequencia$media_acumulada

variancia <- M[i]^2 / P[i] +
    (M[j] - M[i])^2 / (P[j] - P[i]) +
    (media_global - M[j])^2 / (1 - P[j]) -
    media_global^2


# ==================================================
# 8. LIMIARES ÓTIMOS
# ==================================================

melhor_par <- which.max(variancia)

limiares <- frequencia$value[pares[, melhor_par]]

print(limiares)


# ==================================================
# 9. SEGMENTAÇÃO EM TRÊS CLASSES
# ==================================================
# 0 = menor, 1 = intermediária, 2 = maior resposta verde

classes <- classify(
    exg_valido,
    c(-Inf, limiares, Inf)
)

nomes_classes <- c(
    "Menor resposta verde",
    "Resposta intermediária",
    "Maior resposta verde"
)

levels(classes) <- data.frame(
    value = 0:2,
    classe = nomes_classes
)

plot(
    classes,
    main = "Segmentação Multi-Otsu (ExG)",
    col = c("#A67C52", "#F2D16B", "#228B22"),
    mar = c(3, 3, 3, 11)
)


# ==================================================
# 10. QUANTIFICAÇÃO E VALIDAÇÃO
# ==================================================

resultado <- quantificar_classes(classes)

print(resultado)

validacao <- sum(resultado$count) == sum(frequencia$count)

print(validacao)
