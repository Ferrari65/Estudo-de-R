library(terra)

mosaico <- rast("dados/CP_37_TH_53_orthomosaico.tif")

linhas <- nrow(mosaico)
colunas <- ncol(mosaico)

total_pixels <- (linhas * colunas)
resolucao <- res(mosaico)

resolucao_x <- resolucao[1]
resolucao_y <- resolucao[2]

area_pixel_m2 <- resolucao_x * resolucao_y
area_pixel_cm2 <- area_pixel_m2 * 10000

#calculando a área total da imagem em metros quadrados
area_total <- area_pixel_m2 * total_pixels
#Convertendo a área total para hectares
area_total <- area_total / 10000 

#Calculando estatísticas do canal alpha
alpha <- mosaico[[4]]

alpha_mean  <- global(x = alpha, fun = "mean", na.rm = TRUE)
alpha_min   <- global(x = alpha, fun = "min", na.rm = TRUE)
alpha_max   <- global(x = alpha, fun = "max", na.rm= TRUE)

#calculando a frequência de cada valor do canal alpha
alpha_freq <- freq(alpha, digits = 0)

print(area_pixel_m2)
print(area_pixel_cm2)
print(area_total)

print(alpha)
print(alpha_mean)
print(alpha_min)
print(alpha_max)
print(alpha_freq)