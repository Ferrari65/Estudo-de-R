# ==================================================
# CÁLCULO DA ÁREA DO PIXEL
# ==================================================
#
# Pressupõe um raster projetado em metros.
# Exemplo: UTM.
# ==================================================

calcular_area_pixel <- function(raster) {

    resolucao <- terra::res(raster)

    area_m2 <- resolucao[1] * resolucao[2]

    return(area_m2)
}


# ==================================================
# CONVERSÃO DE PIXELS PARA HECTARES
# ==================================================

calcular_area_ha <- function(pixels, area_pixel_m2) {

    area_ha <- (pixels * area_pixel_m2) / 10000

    return(area_ha)
}


# ==================================================
# CÁLCULO PERCENTUAL
# ==================================================

calcular_percentual <- function(parte, total) {

    percentual <- (parte / total) * 100

    return(percentual)
}


# ==================================================
# QUANTIFICAÇÃO DAS CLASSES DE UM RASTER
# ==================================================

quantificar_classes <- function(raster) {

    frequencia <- terra::freq(raster)

    total_pixels <- sum(frequencia$count)

    area_pixel <- calcular_area_pixel(raster)

    frequencia$area_ha <- calcular_area_ha(
        frequencia$count,
        area_pixel
    )

    frequencia$percentual <- calcular_percentual(
        frequencia$count,
        total_pixels
    )

    return(frequencia)
}