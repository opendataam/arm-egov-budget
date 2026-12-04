VENV ?= .venv
PY ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
UV := $(shell command -v uv 2>/dev/null)
RUN = PYTHONPATH=src $(PY) -m arm_egov_budget

.PHONY: help install all collect build translate attachments docs notebook notebooks-generate lab qc snapshot decompress compress-sources extract-xml lint clean

help:
	@echo "make install    create $(VENV) and install the package"
	@echo "make all        collect -> build -> translate -> build -> snapshot -> docs -> notebooks"
	@echo "make collect    collect source pages and XML datasets with manifests"
	@echo "make build      rebuild data/arm_egov_budget.duckdb from the local snapshot"
	@echo "make translate  update the persistent hy/en/ru translation memory"
	@echo "make attachments download linked contract documents (separate, large job)"
	@echo "make docs       generate inventories and the data dictionary"
	@echo "make notebook   execute docs/{en,hy,ru}/examples.ipynb and save outputs"
	@echo "make lab        open a notebook in JupyterLab (LANG=en, hy or ru)"
	@echo "make qc         show stored data quality checks"
	@echo "make snapshot   verify Parquet, compress DuckDB/XML and remove uncompressed copies"
	@echo "make decompress restore the working DuckDB from its verified .zst snapshot"
	@echo "make extract-xml restore original XML files alongside their .zst sources"
	@echo "make lint       run ruff"

install:
ifdef UV
	$(UV) venv --allow-existing --python 3.12 $(VENV)
	$(UV) pip install --python $(VENV)/bin/python -e '.[dev,notebook]'
else
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install -e '.[dev,notebook]'
endif

all: collect build translate build snapshot docs notebook

collect:
	$(RUN) collect

build:
	$(RUN) build

translate:
	$(RUN) translate

attachments:
	$(RUN) attachments

docs:
	$(RUN) docs

notebooks-generate:
	$(PY) scripts/generate_notebooks.py

notebook:
	$(PY) scripts/run_notebook.py

NOTEBOOK_LANG := $(if $(filter en hy ru,$(LANG)),$(LANG),en)
lab:
	$(VENV)/bin/jupyter trust docs/$(NOTEBOOK_LANG)/examples.ipynb
	$(VENV)/bin/jupyter lab docs/$(NOTEBOOK_LANG)/examples.ipynb

qc:
	$(RUN) qc

snapshot:
	$(RUN) snapshot

decompress:
	$(RUN) decompress

compress-sources:
	$(RUN) compress-sources

extract-xml:
	$(RUN) extract-xml

lint:
	$(PY) -m ruff check src scripts

clean:
	rm -f data/arm_egov_budget.duckdb data/*.building.duckdb data/*.decompressing.duckdb data/*.duckdb.wal
	rm -rf data/.reader-* data/.notebook-* data/parquet.building data/parquet.previous
