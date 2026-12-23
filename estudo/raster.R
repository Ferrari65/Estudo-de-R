library(terra)

# ==================================================
# 1. EXTRAÇÃO DAS BANDAS ESPECTRAIS
# ==================================================

extrair_bandas <- function(mosaico) {

    bandas <- list(
        red   = mosaico[[1]],
        green = mosaico[[2]],
        blue  = mosaico[[3]],
        alpha = mosaico[[4]]
    )

    return(bandas)
}


# ==================================================
# 2. MASCARAMENTO DA TRANSPARÊNCIA
# ==================================================

mascarar_transparencia <- function(raster, alpha) {

    raster_valido <- terra::mask(
        x = raster,
        mask = alpha,
        maskvalues = 0
    )

    return(raster_valido)
}


# ==================================================
# 3. CONTAGEM DOS PIXELS EXCLUÍDOS
# ==================================================

contar_pixels_excluidos <- function(raster) {

    pixels <- terra::freq(
        x = raster,
        value = NA
    )

    return(pixels)
}