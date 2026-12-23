# ==================================================
# MÉTODO DE OTSU
# ==================================================
#
# Objetivo:
# Determinar automaticamente o limiar que maximiza
# a variância entre duas classes.
# ==================================================

calcular_otsu <- function(frequencia) {

    if (nrow(frequencia) < 2) {
        stop("Otsu exige pelo menos dois valores distintos.")
    }

    frequencia <- calcular_probabilidades(frequencia)

    frequencia <- calcular_probabilidade_acumulada(
        frequencia
    )

    frequencia <- calcular_media_acumulada(
        frequencia
    )

    media_global <- calcular_media_global(frequencia)

    omega_0 <- frequencia$probabilidade_acumulada
    omega_1 <- 1 - omega_0

    candidatos_validos <- omega_0 > 0 & omega_1 > 0

    candidatos_validos[nrow(frequencia)] <- FALSE


    variancia <- rep(
        NA_real_,
        nrow(frequencia)
    )

    variancia[candidatos_validos] <-
        (
            media_global * omega_0[candidatos_validos] -
            frequencia$media_acumulada[candidatos_validos]
        )^2 /
        (
            omega_0[candidatos_validos] *
            omega_1[candidatos_validos]
        )

    indice_otimo <- which.max(variancia)

    limiar <- frequencia$value[indice_otimo]

    frequencia$variancia_entre_classes <- variancia

    resultado <- list(
        limiar = limiar,
        variancia_maxima = variancia[indice_otimo],
        frequencia = frequencia
    )

    return(resultado)
}


# ==================================================
# SEGMENTAÇÃO BINÁRIA
# ==================================================

segmentar_binario <- function(raster, limiar) {

    segmentacao <- raster > limiar

    return(segmentacao)
}