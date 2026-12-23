# Funções usadas nos scripts 04 e 05.

# Modo "simulado" (padrão), "ficticio", "publico" ou "real". No RStudio, altere a linha
# abaixo; no terminal, use: Rscript R/04_deterioracao.R --publico
modo <- "simulado"
for (opcao in c("ficticio", "publico", "real")) {
    if (paste0("--", opcao) %in% commandArgs(trailingOnly = TRUE)) modo <- opcao
}

pasta_dados <- file.path("dados", modo)
pasta_saida <- file.path("resultados", modo)
dir.create(pasta_saida, recursive = TRUE, showWarnings = FALSE)
aviso <- switch(modo,
    simulado = "DADOS SIMULADOS - apenas teste do código",
    ficticio = "Histórico agrícola FICTÍCIO + Sentinel-2 real - apenas estudo",
    publico = "Dados: Barbosa et al. (2026), CC BY-NC 4.0, DOI 10.57967/hf/6862",
    NULL
)
message("Modo: ", toupper(modo))

carregar_modelagem <- function() {
    arquivo <- file.path(pasta_dados, "modelagem.csv")
    if (!file.exists(arquivo)) {
        stop("Rode antes os scripts Python 01 a 03, na raiz do projeto.")
    }
    read.csv(arquivo, colClasses = c(talhao = "character"))
}

calcular_metricas <- function(real, previsto) {
    data.frame(
        n = length(real),
        rmse = sqrt(mean((real - previsto)^2)),
        mae = mean(abs(real - previsto)),
        r2 = 1 - sum((real - previsto)^2) / sum((real - mean(real))^2)
    )
}

# Categorias raras viram "outra"; categoria nunca vista no treino recebe
# "outra" ou, se ela não existir, a mais comum.
ajustar_categorias <- function(treino, teste, colunas, minimo = 5) {
    for (coluna in colunas) {
        a <- as.character(treino[[coluna]])
        b <- as.character(teste[[coluna]])
        a[is.na(a)] <- "outra"
        contagem <- table(a)
        comuns <- names(contagem)[contagem >= minimo]
        a[!a %in% comuns] <- "outra"
        reserva <- if ("outra" %in% a) "outra" else names(which.max(table(a)))
        b[!b %in% a] <- reserva
        niveis <- sort(unique(a))
        treino[[coluna]] <- factor(a, levels = niveis)
        teste[[coluna]] <- factor(b, levels = niveis)
    }
    list(treino = treino, teste = teste)
}
