library(terra)
library(RColorBrewer)
# ==================================================
# PALETAS CARTOGRÁFICAS
# ==================================================

criar_paleta <- function(nome = "RdYlGn", n = 100) {

    if (nome == "Viridis") {

        return(viridis::viridis(n))

    }

    max_cores <- RColorBrewer::brewer.pal.info[
        nome,
        "maxcolors"
    ]

    paleta <- colorRampPalette(
        RColorBrewer::brewer.pal(max_cores, nome)
    )(n)

    return(paleta)
}


# ==================================================
# VISUALIZAÇÃO DE ÍNDICES ESPECTRAIS
# ==================================================

plotar_indice <- function(
    raster,
    titulo,
    paleta = "RdYlGn"
) {

    terra::plot(
        raster,
        main = titulo,
        col = criar_paleta(paleta)
    )
}


# ==================================================
# HISTOGRAMA ESPECTRAL
# ==================================================

plotar_histograma <- function(
    raster,
    nome_indice,
    intervalos = 100
) {

    hist(
        raster,
        main = paste("Distribuição de", nome_indice),
        xlab = nome_indice,
        ylab = "Frequência",
        col = "darkgreen",
        breaks = intervalos
    )
}


# ==================================================
# DISTRIBUIÇÃO COM LIMIAR DE OTSU
# ==================================================

plotar_otsu <- function(frequencia, limiar) {

    plot(
        frequencia$value,
        frequencia$count,
        type = "h",
        main = "Distribuição - Método de Otsu",
        xlab = "Valores do índice",
        ylab = "Quantidade de pixels",
        col = "darkgreen"
    )

    abline(
        v = limiar,
        col = "red",
        lwd = 2,
        lty = 2
    )

    legend(
        "topright",
        legend = paste("Limiar:", limiar),
        col = "red",
        lty = 2,
        lwd = 2
    )
}


# ==================================================
# VISUALIZAÇÃO DA SEGMENTAÇÃO BINÁRIA
# ==================================================

plotar_segmentacao <- function(raster) {

    terra::plot(
        raster,
        main = "Segmentação da cobertura verde",
        type = "classes",
        col = c("#A67C52", "#228B22"),
        levels = c(
            "Menor resposta verde",
            "Maior resposta verde"
        )
    )
}