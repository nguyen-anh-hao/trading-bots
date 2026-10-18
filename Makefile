.DEFAULT_GOAL := help
SHELL := /bin/bash

ifneq (,$(wildcard .env))
include .env
export
endif

PYTHON ?= python
VENV := .venv
ifeq ($(OS),Windows_NT)
VENV_PY := $(VENV)/Scripts/python.exe
else
VENV_PY := $(VENV)/bin/python
endif

.PHONY: help env install run smoke test locust check clean

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-10s %s\n", $$1, $$2}'

env: ## Create .env from .env.example when missing
	@test -f .env || cp .env.example .env

$(VENV)/.installed: noise-trader-py/requirements-dev.txt
	$(PYTHON) -m venv $(VENV)
	$(VENV_PY) -m pip install --upgrade pip
	$(VENV_PY) -m pip install -r noise-trader-py/requirements-dev.txt
	@touch $(VENV)/.installed

install: $(VENV)/.installed ## Create the virtualenv and install dependencies

run: env install ## Run the continuous simulator
	$(VENV_PY) noise-trader-py/main.py

smoke: env install ## Run the endpoint coverage smoke test
	$(VENV_PY) noise-trader-py/main.py --smoke

test: install ## Run the unit tests
	$(VENV_PY) -m pytest -q noise-trader-py/tests

locust: env install ## Start Locust with the configured gateway
	cd noise-trader-py && ../$(VENV_PY) -m locust -f locustfile.py --host $(GATEWAY_URL)

check: test ## Run the unit tests

clean: ## Remove the virtualenv and caches
	rm -rf $(VENV) noise-trader-py/.pytest_cache
	rm -rf noise-trader-py/**/__pycache__
