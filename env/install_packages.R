# Reproduce the R library used for the MOSAIC evaluation.
# Ubuntu 20.04 (focal), R 4.5. Usage:
#   nice -n 10 Rscript --vanilla env/install_packages.R > env/install.log 2>&1
# Only the personal library below is written. Nothing already installed is replaced.

snapshot <- "2026-01-15"  # all packages and dependencies have focal binaries for R 4.5
packages <- c("rstan", "StanHeaders", "Rcpp", "RcppArmadillo", "tidyverse", "pheatmap",
              "gridExtra", "latex2exp", "ggpubr", "vegan", "arrow", "duckdb", "sf",
              "terra", "remotes")

stopifnot(getRversion() >= "4.5.0", getRversion() < "4.6.0")
lib <- path.expand("~/R/x86_64-pc-linux-gnu-library/4.5")
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(lib, .Library), include.site = FALSE)

binary_repo <- paste0("https://packagemanager.posit.co/cran/__linux__/focal/", snapshot)
source_repo <- paste0("https://packagemanager.posit.co/cran/", snapshot)
options(
  timeout = 1800,
  # Package Manager only serves Linux binaries to this form of user agent
  HTTPUserAgent = sprintf("R/%s R (%s)", getRversion(),
                          paste(getRversion(), R.version$platform, R.version$arch, R.version$os))
)
# At most 8 compilation processes: 2 packages at a time, 4 make jobs each
Sys.setenv(MAKEFLAGS = "-j4", OPENBLAS_NUM_THREADS = "1")

missing <- setdiff(packages, rownames(installed.packages(lib.loc = lib)))
if (length(missing)) install.packages(missing, lib = lib, repos = binary_repo, Ncpus = 2L)

# A binary may be linked to other system library versions (GDAL, GEOS, PROJ).
# Each package is loaded in a fresh process; those that fail are compiled from source.
loads <- function(p) {
  code <- sprintf(".libPaths(c('%s', .Library), include.site = FALSE); library(%s)", lib, p)
  system2(file.path(R.home("bin"), "Rscript"), c("--vanilla", "-e", shQuote(code))) == 0
}
failed <- packages[!vapply(packages, loads, logical(1))]
if (length(failed)) {
  message("Compiled from source: ", paste(failed, collapse = ", "))
  install.packages(failed, lib = lib, repos = source_repo, type = "source", Ncpus = 2L)
  failed <- failed[!vapply(failed, loads, logical(1))]
}

ip <- installed.packages(lib.loc = lib)
print(ip[rownames(ip) %in% packages, c("Version", "Built")], quote = FALSE)
cat("Packages in library:", nrow(ip), "\n")
if (length(failed)) stop("Do not load: ", paste(failed, collapse = ", "))
cat("INSTALL_OK snapshot", snapshot, "\n")
