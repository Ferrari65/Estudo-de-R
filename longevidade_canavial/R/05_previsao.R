# ==================================================
# 05 - O SATÉLITE ANTECIPA A QUEDA DE TCH?
# ==================================================
# Compara duas situações, sempre nos mesmos talhões:
#   historico: corte, variedade, solo e TCH anterior
#   satelite:  as mesmas variáveis + NDVI e NDRE até N dias
#
# Validação: treina nas safras passadas e testa na seguinte,
# como aconteceria na prática.
# ==================================================

library(ranger)
library(ggplot2)
source("R/funcoes.R")
set.seed(42)

QUEDA <- 0.15            # queda relevante: 15% abaixo da safra anterior
MIN_SAFRAS_TREINO <- 2
MIN_LINHAS_TREINO <- if (modo == "publico") 20 else 30  # base pública: 12 talhões

dados <- carregar_modelagem()
nomes_dias <- grep("^ndre_media_", names(dados), value = TRUE)
dias <- sort(as.integer(sub("ndre_media_", "", nomes_dias)))

historico <- c("corte", "variedade", "solo", "tch_anterior")
categorias <- c("variedade", "solo")
variaveis_satelite <- function(d) {
    paste0(c("ndvi_media_", "ndvi_max_", "ndre_media_", "ndre_max_"), d)
}

prever <- function(treino, teste, variaveis, metodo) {
    ajustados <- ajustar_categorias(treino, teste, categorias)
    treino <- ajustados$treino
    teste <- ajustados$teste
    # Uma categoria com um só nível não pode entrar na regressão.
    uteis <- variaveis[sapply(variaveis, function(v) {
        length(unique(treino[[v]])) > 1
    })]
    formula <- reformulate(uteis, "tch")
    if (metodo == "regressao") {
        return(unname(predict(lm(formula, treino), teste)))
    }
    floresta <- ranger(formula, treino, num.trees = 500, seed = 42)
    predict(floresta, teste)$predictions
}

# ---------- 1. Validação em safras futuras ----------

previsoes <- list()
for (d in dias) {
    todas <- c(historico, variaveis_satelite(d))
    completos <- dados[complete.cases(dados[, c("tch", "corte", "tch_anterior",
                                               variaveis_satelite(d))]), ]
    safras <- sort(unique(completos$safra))
    if (length(safras) <= MIN_SAFRAS_TREINO) next
    for (s in safras[-seq_len(MIN_SAFRAS_TREINO)]) {
        treino <- completos[completos$safra < s, ]
        teste <- completos[completos$safra == s, ]
        if (nrow(treino) < MIN_LINHAS_TREINO) next
        for (metodo in c("regressao", "floresta")) {
            for (conjunto in c("historico", "satelite")) {
                usadas <- if (conjunto == "historico") historico else todas
                previsoes[[length(previsoes) + 1]] <- data.frame(
                    dias = d, metodo, conjunto, safra = s,
                    talhao = teste$talhao, tch = teste$tch,
                    tch_anterior = teste$tch_anterior,
                    previsto = prever(treino, teste, usadas, metodo)
                )
            }
        }
    }
}
if (length(previsoes) == 0) {
    stop("Dados insuficientes: são necessárias ao menos 3 safras com TCH, ",
         "TCH anterior e imagens, e ", MIN_LINHAS_TREINO, " linhas de treino.")
}
previsoes <- do.call(rbind, previsoes)
write.csv(previsoes, file.path(pasta_saida, "previsoes_validacao.csv"),
          row.names = FALSE)

# ---------- 2. Métricas ----------

grupos <- split(previsoes, previsoes[, c("dias", "metodo", "conjunto")], drop = TRUE)
metricas <- do.call(rbind, lapply(grupos, function(g) {
    caiu <- g$tch < (1 - QUEDA) * g$tch_anterior
    alerta <- g$previsto < (1 - QUEDA) * g$tch_anterior
    cbind(
        g[1, c("dias", "metodo", "conjunto")],
        calcular_metricas(g$tch, g$previsto),
        quedas_reais = sum(caiu),
        # Das quedas que ocorreram, quantas foram avisadas?
        quedas_detectadas = if (any(caiu)) mean(alerta[caiu]) else NA,
        # Dos alertas emitidos, quantos estavam certos?
        alertas_corretos = if (any(alerta)) mean(caiu[alerta]) else NA
    )
}))
metricas <- metricas[order(metricas$dias, metricas$rmse), ]
write.csv(metricas, file.path(pasta_saida, "metricas.csv"), row.names = FALSE)
print(format(metricas, digits = 3), row.names = FALSE)

grafico <- ggplot(metricas, aes(factor(dias), rmse, fill = conjunto)) +
    geom_col(position = "dodge") +
    facet_wrap(~metodo, labeller = as_labeller(c(
        floresta = "Random Forest", regressao = "Regressão linear"))) +
    scale_fill_manual(values = c(historico = "#A67C52", satelite = "#228B22"),
                      labels = c("Só histórico", "Histórico + satélite")) +
    labs(title = "Erro da previsão de TCH em safras não vistas",
         subtitle = "Quanto menor, melhor",
         x = "Dias após o corte", y = "RMSE (t/ha)", fill = NULL, caption = aviso) +
    theme_minimal() +
    theme(legend.position = "bottom")
ggsave(file.path(pasta_saida, "erro_previsao.png"), grafico,
       width = 8, height = 5, dpi = 150, bg = "white")

# ---------- 3. Previsão da safra ainda não colhida ----------

atual <- dados[is.na(dados$tch) & dados$safra == max(dados$safra), ]
saida <- list()
restantes <- atual$talhao
for (d in rev(sort(unique(metricas$dias)))) {  # usa a janela mais longa disponível
    precisa <- c("corte", "tch_anterior", variaveis_satelite(d))
    teste <- atual[atual$talhao %in% restantes & complete.cases(atual[, precisa]), ]
    if (nrow(teste) == 0) next
    melhor <- metricas[metricas$dias == d, ][1, ]  # menor RMSE
    usadas <- if (melhor$conjunto == "historico") historico else
        c(historico, variaveis_satelite(d))
    treino <- dados[complete.cases(dados[, c("tch", precisa)]), ]
    saida[[length(saida) + 1]] <- data.frame(
        teste[, c("talhao", "fazenda", "safra", "corte", "variedade", "solo",
                  "tch_anterior")],
        tch_previsto = round(prever(treino, teste, usadas, melhor$metodo), 1),
        dias_usados = d,
        modelo = paste(melhor$metodo, melhor$conjunto, sep = " + "),
        erro_tipico = round(melhor$rmse, 1)
    )
    restantes <- setdiff(restantes, teste$talhao)
}
if (length(saida) > 0) {
    saida <- do.call(rbind, saida)
    saida$variacao_pct <- round(100 * (saida$tch_previsto / saida$tch_anterior - 1), 1)
    saida <- saida[order(saida$variacao_pct), ]
    saida$prioridade <- seq_len(nrow(saida))
    write.csv(saida, file.path(pasta_saida, "previsao_safra_atual.csv"),
              row.names = FALSE)
    cat("\nPrioridade de vistoria:\n")
    print(head(saida[, c("prioridade", "talhao", "corte", "tch_anterior",
                         "tch_previsto", "variacao_pct")], 10), row.names = FALSE)
} else {
    message("Sem talhões da safra atual com dados suficientes para prever.")
}
