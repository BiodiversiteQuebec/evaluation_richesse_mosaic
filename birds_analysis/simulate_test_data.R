# Simulated data in the format of the bird files, to test fitBirds.R without real data.
# Usage: Rscript birds_analysis/simulate_test_data.R <empty folder>
#
# 20 regions, up to 24 years, 400 species. Includes the hard cases of the real data:
# a region with a single year, years with very few visits, species seen every year,
# two regions with the same name, and latitude strongly correlated with temperature.

out = commandArgs(trailingOnly = TRUE)[1]
if (is.na(out)) stop("Give the output folder.")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
if (length(list.files(out)) > 0) stop(out, " is not empty.")
set.seed(1)

level = "cadre_eco_1"
Q = 20
N = 420
years = 2000:2023
lat = sort(runif(Q, 45, 61))
n = c(rep(24, 12), sample(5:23, 7), 1)
region_id = 1000 + seq_len(Q)
region_name = paste("Region", LETTERS[seq_len(Q)])
region_name[5] = region_name[4]

rows = list()
effort = list()
for (q in seq_len(Q)) {
  mean_visits = exp(11 - 0.6 * (lat[q] - 45))
  p_region = rbeta(N, 0.5, 0.5 + 0.1 * (lat[q] - 45))
  for (y in sort(sample(years, n[q]))) {
    visits = max(1, rpois(1, mean_visits))
    detected = p_region * (1 - exp(-visits / 50))
    present = rbinom(N, 1, detected)
    present[sample(20, 1)] = 1   # no empty sample
    rows[[paste(region_id[q], y, sep = "_")]] = present
    effort[[length(effort) + 1]] = data.frame(niveau = level, region_id = region_id[q], annee = y,
                                              region_nom = region_name[q], visites_total = visits)
  }
}
Y = do.call(rbind, rows)
colnames(Y) = paste("Genus", sprintf("species%03d", seq_len(N)))
Y = Y[, colSums(Y) > 0]

arrow::write_parquet(data.frame(rowname = rownames(Y), Y, check.names = FALSE),
                     file.path(out, paste0("Y_", level, "_2000_2023.parquet")))
arrow::write_parquet(data.frame(site = seq_len(Q), region_id = region_id, lon = runif(Q, -79, -60),
                                lat = lat, temp_mean = 6 - 0.8 * (lat - 45) + rnorm(Q, 0, 0.5),
                                prec_mean = 1100 - 30 * (lat - 45) + rnorm(Q, 0, 60), n = n),
                     file.path(out, paste0("Xgroup_", level, "_2000_2023.parquet")))
write.csv(do.call(rbind, effort), file.path(out, "regions_annees.csv"), row.names = FALSE,
          fileEncoding = "UTF-8")
cat("simulated:", nrow(Y), "samples,", ncol(Y), "species,", Q, "regions\n")
