# Figures of the downscale-rs paper. Each script reads tables from
# ../results (or ../../data) and writes a vector PDF plus a 300-dpi preview
# to out/. Regenerate the tables first with the scripts listed in README.md.
PY ?= ../../.venv/bin/python
FIGS = fig01_architecture fig02_parity fig03_window fig04_reverse_split fig05_stations fig06_gcm fig07_grid

all: $(FIGS:%=out/%.pdf)

out/%.pdf: %.py style.py
	$(PY) $<

out/fig01_architecture.pdf: fig01_architecture.py
	$(PY) $<

clean:
	rm -f out/*.pdf out/*.svg out/*_preview.png

.PHONY: all clean
