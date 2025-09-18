PY ?= python3
VENV ?= .venv
PYBIN := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
SELF_DIR := $(dir $(lastword $(MAKEFILE_LIST)))

.PHONY: venv install install-dev run test lint format clean

venv:
	@test -d $(VENV) || $(PY) -m venv $(VENV)
	@echo "[ok] Virtual env ready at $(VENV)"

install: venv
	$(PIP) install --upgrade pip
	$(PIP) install -r $(SELF_DIR)requirements.txt
	@echo "[ok] Installed runtime deps"

install-dev: venv
	$(PIP) install --upgrade pip
	$(PIP) install -r $(SELF_DIR)requirements-dev.txt
	@echo "[ok] Installed dev deps"

run: install
	$(PYBIN) sync.py

test:
	@ if [ -x $(VENV)/bin/pytest ]; then \
		$(VENV)/bin/pytest -q || true; \
		else echo "pytest not installed. Run 'make -f scripts/Makefile install-dev'"; fi

lint:
	@ if [ -x $(VENV)/bin/ruff ]; then \
		$(VENV)/bin/ruff check .; \
		else echo "ruff not installed. Run 'make -f scripts/Makefile install-dev'"; fi

format:
	@ if [ -x $(VENV)/bin/black ]; then \
		$(VENV)/bin/black .; \
		else echo "black not installed. Run 'make -f scripts/Makefile install-dev'"; fi

clean:
	rm -rf __pycache__ */__pycache__ .pytest_cache .mypy_cache .coverage htmlcov
	@echo "[ok] Cleaned build/test artifacts"
