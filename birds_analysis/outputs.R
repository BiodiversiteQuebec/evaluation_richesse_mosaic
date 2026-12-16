# Storage of the outputs of fitBirds.R.
#
# Every output is a static file. Its size decides where it goes:
#   up to MAX_REPO_MB : results_dir, in the repository (figures, tables)
#   above             : large_dir, outside the repository, to be put on Arbutus
# outputs.csv, in results_dir, lists every file with its size and location.

MAX_REPO_MB = 5

# writer: a function that takes a file path and writes the output there
save_output = function(name, writer) {
  dir.create(results_dir, recursive = TRUE, showWarnings = FALSE)
  dir.create(large_dir, recursive = TRUE, showWarnings = FALSE)
  in_repo = file.path(results_dir, name)
  in_large = file.path(large_dir, name)
  unlink(c(in_repo, in_large))   # no stale copy if the size changed side

  writer(in_large)
  size_mb = file.size(in_large) / 1e6
  location = if (size_mb <= MAX_REPO_MB) "repo" else "arbutus"
  if (location == "repo") {
    stopifnot(file.copy(in_large, in_repo))
    unlink(in_large)
  }

  manifest = file.path(results_dir, "outputs.csv")
  rows = if (file.exists(manifest)) read.csv(manifest) else NULL
  rows = rbind(rows[rows$file != name, ],
               data.frame(file = name, size_mb = round(size_mb, 3), location = location))
  write.csv(rows[order(rows$file), ], manifest, row.names = FALSE)
  cat(sprintf("saved %s (%.2f MB, %s)\n", name, size_mb, location))
}

save_table = function(name, df) {
  save_output(name, function(f) write.csv(df, f, row.names = FALSE, fileEncoding = "UTF-8"))
}

save_plot = function(name, plot, width, height) {
  save_output(name, function(f) ggsave(f, plot = plot, width = width, height = height, bg = "white"))
}
