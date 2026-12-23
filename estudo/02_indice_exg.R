
library(terra)
library(RColorBrewer)
library(viridis)

# ==========================================
# 1. CARREGAMENTO DO ORTOMOSAICO
# ==========================================

mosaico <- rast("dados/CP_37_TH_53_orthomosaico.tif")


# ==========================================
# 2. EXTRAÇÃO DAS BANDAS
# ==========================================

red <- mosaico[[1]]
green <- mosaico[[2]]
blue <- mosaico[[3]]
alpha <- mosaico[[4]]


# ==========================================
# 3. CÁLCULO DO EXCESS GREEN (ExG)
# ==========================================

exg <- 2 * green - red - blue


# ==========================================
# 4. MASCARAMENTO DOS PIXELS TRANSPARENTES
# ==========================================

exg_valido <- mask(
    x = exg,
    mask = alpha,
    maskvalues = 0
)


# ==========================================
# 5. PALETAS DE CORES
# ==========================================

paleta_RdYlGn <- colorRampPalette(
    brewer.pal(11, "RdYlGn")
)(100)

paleta_YlGn <- colorRampPalette(
    brewer.pal(9, "YlGn")
)(100)

paleta_Viridis <- viridis(100)


# ==========================================
# 6. VISUALIZAÇÃO COMPARATIVA
# ==========================================

par(mfrow = c(1, 3))

plot(
    exg_valido,
    main = "ExG - RdYlGn",
    col = paleta_RdYlGn
)

plot(
    exg_valido,
    main = "ExG - YlGn",
    col = paleta_YlGn
)

plot(
    exg_valido,
    main = "ExG - Viridis",
    col = paleta_Viridis
)

par(mfrow = c(1, 1))


# ==========================================
# 7. VALIDAÇÃO DOS PIXELS EXCLUÍDOS
# ==========================================

pixels_excluidos <- freq(
    x = exg_valido,
    value = NA
)

print(pixels_excluidos)


# ==========================================
# 8. ESTATÍSTICAS DESCRITIVAS
# ==========================================

estatisticas_exg <- global(
    x = exg_valido,
    fun = c("min", "max", "mean", "sd"),
    na.rm = TRUE
)

print(estatisticas_exg)


# ==========================================
# 9. HISTOGRAMA ESPECTRAL
# ==========================================

hist(
    exg_valido,
    main = "Distribuição espectral do ExG",
    xlab = "Valores do ExG",
    ylab = "Frequência",
    col = "darkgreen",
    breaks = 100
)


# ==========================================
# 10. DISTRIBUIÇÃO DE FREQUÊNCIA
# ==========================================

frequencia_exg <- freq(
    x = exg_valido,
    digits = 0
)

# Garantir a ordenação crescente dos valores
frequencia_exg <- frequencia_exg[
    order(frequencia_exg$value),
]

# Total de pixels válidos
total_pixels_exg <- sum(frequencia_exg$count)

print(total_pixels_exg)


# ==========================================
# 11. PROBABILIDADE DE OCORRÊNCIA
# ==========================================

frequencia_exg$probabilidade <-
    frequencia_exg$count / total_pixels_exg

# Validar a soma das probabilidades
soma_probabilidades <- sum(
    frequencia_exg$probabilidade
)

print(soma_probabilidades)


# ==========================================
# 12. PROBABILIDADE ACUMULADA
# ==========================================

frequencia_exg$probabilidade_acumulada <- cumsum(
    frequencia_exg$probabilidade
)


# ==========================================
# 13. MÉDIA PONDERADA ACUMULADA
# ==========================================

frequencia_exg$media_acumulada <- cumsum(
    frequencia_exg$value *
    frequencia_exg$probabilidade
)

media_global <- sum(
    frequencia_exg$value *
    frequencia_exg$probabilidade
)

print(media_global)


# ==========================================
# 14. MÉTODO DE OTSU
# ==========================================

omega_0 <- frequencia_exg$probabilidade_acumulada
omega_1 <- 1 - omega_0

# Evitar divisões por zero
candidatos_validos <- omega_0 > 0 & omega_1 > 0

# Inicializar vetor de variâncias
variancia_entre_classes <- rep(
    NA_real_,
    nrow(frequencia_exg)
)

# Calcular a variância entre classes
variancia_entre_classes[candidatos_validos] <-
    (
        media_global * omega_0[candidatos_validos] -
        frequencia_exg$media_acumulada[candidatos_validos]
    )^2 /
    (
        omega_0[candidatos_validos] *
        omega_1[candidatos_validos]
    )

frequencia_exg$variancia_entre_classes <-
    variancia_entre_classes

# Encontrar o limiar ótimo
indice_otimo <- which.max(
    frequencia_exg$variancia_entre_classes
)

limiar_otsu <- frequencia_exg$value[indice_otimo]

print(limiar_otsu)


# ==========================================
# 15. VISUALIZAÇÃO DO LIMIAR DE OTSU
# ==========================================

plot(
    frequencia_exg$value,
    frequencia_exg$count,
    type = "h",
    main = "Distribuição ExG - Método de Otsu",
    xlab = "Valores do ExG",
    ylab = "Quantidade de pixels",
    col = "darkgreen"
)

abline(
    v = limiar_otsu,
    col = "red",
    lwd = 2,
    lty = 2
)

legend(
    "topright",
    legend = paste("Limiar de Otsu:", limiar_otsu),
    col = "red",
    lty = 2,
    lwd = 2
)


# ==========================================
# 16. SEGMENTAÇÃO DA COBERTURA VERDE
# ==========================================

vegetacao <- exg_valido > limiar_otsu

plot(
    vegetacao,
    main = "Segmentação da cobertura verde",
    type = "classes",
    col = c("#A67C52", "#228B22"),
    levels = c(
        "Menor resposta verde",
        "Maior resposta verde"
    )
)


# ==========================================
# 17. QUANTIFICAÇÃO DOS PIXELS
# ==========================================

frequencia_vegetacao <- freq(vegetacao)

pixels_vegetacao <- sum(
    frequencia_vegetacao$count[
        frequencia_vegetacao$value == 1
    ]
)

pixels_nao_vegetacao <- sum(
    frequencia_vegetacao$count[
        frequencia_vegetacao$value == 0
    ]
)


# ==========================================
# 18. CÁLCULO DA ÁREA
# ==========================================

resolucao <- res(mosaico)

area_pixel_m2 <- resolucao[1] * resolucao[2]

area_total_ha <-
    (total_pixels_exg * area_pixel_m2) / 10000

area_vegetacao_ha <-
    (pixels_vegetacao * area_pixel_m2) / 10000

area_nao_vegetacao_ha <-
    (pixels_nao_vegetacao * area_pixel_m2) / 10000


# ==========================================
# 19. PORCENTAGEM DE COBERTURA VERDE
# ==========================================

percentual_vegetacao <-
    (pixels_vegetacao / total_pixels_exg) * 100

percentual_nao_vegetacao <-
    (pixels_nao_vegetacao / total_pixels_exg) * 100


# ==========================================
# 20. RELATÓRIO FINAL
# ==========================================

resultado <- data.frame(
    Indicador = c(
        "Limiar de Otsu",
        "Pixels válidos",
        "Pixels com maior resposta verde",
        "Pixels com menor resposta verde",
        "Área total válida (ha)",
        "Área com maior resposta verde (ha)",
        "Área com menor resposta verde (ha)",
        "Cobertura verde estimada (%)",
        "Menor resposta verde (%)"
    ),
    Valor = c(
        limiar_otsu,
        total_pixels_exg,
        pixels_vegetacao,
        pixels_nao_vegetacao,
        area_total_ha,
        area_vegetacao_ha,
        area_nao_vegetacao_ha,
        percentual_vegetacao,
        percentual_nao_vegetacao
    )
)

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

plot(
    vegetacao,
    main = "Segmentação - Otsu",
    type = "classes",
    col = c("#A67C52", "#228B22"),
    levels = c(
        "Menor resposta verde",
        "Maior resposta verde"
    )
)

par(mfrow = c(1, 1))