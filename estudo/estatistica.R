# ==================================================
# ESTATÍSTICA DESCRITIVA
# ==================================================

calcular_estatisticas <- function(raster) {

    estatisticas <- terra::global(
        x = raster,
        fun = c("min", "max", "mean", "sd"),
        na.rm = TRUE
    )

    return(estatisticas)
}


# ==================================================
# DISTRIBUIÇÃO DE FREQUÊNCIA
# ==================================================

calcular_frequencia <- function(raster, digits = 0) {

    frequencia <- terra::freq(
        x = raster,
        digits = digits
    )

    frequencia <- frequencia[
        order(frequencia$value),
    ]

    return(frequencia)
}


# ==================================================
# PROBABILIDADE DE OCORRÊNCIA
# ==================================================

calcular_probabilidades <- function(frequencia) {

    total_pixels <- sum(frequencia$count)

    frequencia$probabilidade <-
        frequencia$count / total_pixels

    return(frequencia)
}


# ==================================================
# PROBABILIDADE ACUMULADA
# ==================================================

calcular_probabilidade_acumulada <- function(frequencia) {

    frequencia$probabilidade_acumulada <- cumsum(
        frequencia$probabilidade
    )

    return(frequencia)
}


# ==================================================
# MOMENTO PONDERADO ACUMULADO
# ==================================================

calcular_media_acumulada <- function(frequencia) {

    frequencia$media_acumulada <- cumsum(
        frequencia$value *
        frequencia$probabilidade
    )

    return(frequencia)
}


# ==================================================
# MÉDIA GLOBAL PONDERADA
# ==================================================

calcular_media_global <- function(frequencia) {

    media <- sum(
        frequencia$value *
        frequencia$probabilidade
    )

    return(media)
}