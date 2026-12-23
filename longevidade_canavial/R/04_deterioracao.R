# ==================================================
# 04 - VELOCIDADE DE DETERIORAÇÃO DE CADA TALHÃO
# ==================================================
# Pergunta: quantas t/ha cada talhão perde por corte?
#
# Modelo misto: existe uma perda média geral (corte) e cada
# talhão pode perder mais ou menos do que ela (corte | talhao).
# O termo (1 | safra) separa o efeito de anos bons e ruins.
# ==================================================

library(lme4)
library(ggplot2)
source("R/funcoes.R")

dados <- carregar_modelagem()
dados <- dados[!is.na(dados$tch), ]
dados <- dados[complete.cases(dados[, c("corte", "variedade", "solo")]), ]

# Talhões com menos de 3 colheitas não permitem estimar tendência.
colheitas <- table(dados$talhao)
dados <- dados[dados$talhao %in% names(colheitas)[colheitas >= 3], ]
dados$corte0 <- dados$corte - 1   # 0 = cana-planta

modelo <- lmer(
    tch ~ corte0 + variedade + solo + (1 + corte0 | talhao) + (1 | safra),
    data = dados
)
print(summary(modelo))
if (isSingular(modelo)) {
    message("Aviso: ajuste singular. Há poucos dados para separar os talhões; ",
            "interprete as diferenças entre eles com cautela.")
}

# Perda do talhão = perda média + desvio do próprio talhão
perda <- fixef(modelo)["corte0"] + ranef(modelo)$talhao[, "corte0"]
talhoes <- data.frame(
    talhao = rownames(ranef(modelo)$talhao),
    variacao_t_ha_por_corte = round(perda, 2),
    colheitas = as.integer(colheitas[rownames(ranef(modelo)$talhao)])
)
talhoes <- talhoes[order(talhoes$variacao_t_ha_por_corte), ]
write.csv(talhoes, file.path(pasta_saida, "deterioracao_talhoes.csv"),
          row.names = FALSE)

grafico <- ggplot(dados, aes(corte, tch)) +
    geom_line(aes(group = interaction(talhao, safra - corte)),
              colour = "grey75", alpha = 0.5) +
    stat_summary(fun = mean, geom = "line", colour = "#228B22", linewidth = 1.2) +
    stat_summary(fun = mean, geom = "point", colour = "#228B22", size = 2) +
    labs(title = "Produtividade por corte",
         subtitle = "Cinza: cada canavial. Verde: média.",
         x = "Corte", y = "TCH (t/ha)", caption = aviso) +
    theme_minimal()
ggsave(file.path(pasta_saida, "produtividade_por_corte.png"), grafico,
       width = 8, height = 5, dpi = 150, bg = "white")

cat("\nTalhões que perdem mais rápido:\n")
print(head(talhoes, 10), row.names = FALSE)
