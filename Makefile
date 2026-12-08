SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c
.DEFAULT_GOAL := help

PORT ?= $(or $(KIROCREW_PORT),5476)
# $(MAKEFILE_LIST) is just this file here, so $(strip ...) keeps a path with single spaces whole.
# With extra makefiles (MAKEFILES, -f twice) or a double space ROOT does not resolve: clean refuses.
ROOT := $(shell cd "$$(dirname "$(strip $(MAKEFILE_LIST))")" && pwd)
PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

# region snippet:make-setup-target
CREW_MIN ?= 0.14.2
CREW_TESTED ?= 0.14.3
CREW_INSTALLER ?= https://download.crew.kiro.dev/cli.sh
export PATH := $(HOME)/.local/bin:$(PATH)

setup: ## Install or validate Kiro Crew, then run setup and doctor
	@python3 scripts/crew_version.py --min $(CREW_MIN) || { rc=$$?; \
	  [ $$rc -ne 3 ] || exit $$rc; \
	  curl -fsSL $(CREW_INSTALLER) | sh -s -- --version $(CREW_TESTED); }
# --agent-only: non-interactive. Run plain 'kirocrew setup' to change workspace or timezone.
	kirocrew setup --agent-only
	kirocrew doctor
	@echo "Next: sign in to Kiro (dashboard > Settings > Kiro account), then: make check-gateway"
# endregion snippet:make-setup-target

check-gateway: ## After sign-in: doctor, status, and the dashboard port
	kirocrew doctor
	kirocrew status
	@curl -fsS -o /dev/null http://localhost:$(PORT)/ && echo "gateway: running on port $(PORT)"

seed: check-python ## Plant 6 deterministic issues in sample-repo/ and write expected-issues.json
	@$(PYTHON) scripts/seed_issues.py

SKILLS_DIR ?= $(HOME)/.kiro/crew/skills

install-skill: ## Copy skills/repo-hygiene into Crew's skills folder
	mkdir -p $(SKILLS_DIR)
	cp -r skills/repo-hygiene $(SKILLS_DIR)/

bot-export: check-python ## Build bot/hygiene-bot.kirobot (hand-made bundle, optional)
	@$(PYTHON) scripts/build_kirobot.py

check-captures: check-python ## List evidence a human must capture on a signed-in run
	@$(PYTHON) scripts/check_captures.py

REPORT ?= reports/latest.md

verify-report: check-python ## Exit 0 only if every seeded issue ID is in $(REPORT)
	@$(PYTHON) scripts/verify_report.py --report "$(REPORT)"

# region snippet:credits-make-targets
TRIGGER ?= manual
SOURCE ?= usage-footer

log-credits: check-python ## Log one bot run: make log-credits CREDITS=<number> MODEL=<model> [TRIGGER=scheduled]
	@$(PYTHON) scripts/log_credits.py --trigger "$(TRIGGER)" --model "$(MODEL)" \
	  --credits "$(CREDITS)" --source "$(SOURCE)"

check-credits-log: check-python ## credits-log.csv rows must match runs.log, every credits value set
	@$(PYTHON) scripts/log_credits.py --check
# endregion snippet:credits-make-targets

check-boundary: check-python ## Check main checkout and any bot worktrees are clean after declining an edit
	@$(PYTHON) scripts/check_boundary.py

# region snippet:make-clean-target
# One && chain on one line: a refusing guard stops everything after it, even under `make -i`.
clean: ## Remove the schedule, reset sample-repo, delete the seeded files
	@{ [ -n "$(ROOT)" ] && [ -f "$(ROOT)/Makefile" ] && [ -f "$(ROOT)/scripts/clean_guard.py" ] \
	  || { echo "make clean: cannot locate this Makefile's folder (ROOT='$(ROOT)')" >&2; exit 1; }; } \
	  && cd "$(ROOT)" && $(PYTHON) scripts/clean_guard.py \
	  && $(PYTHON) scripts/remove_schedule.py \
	  && { [ ! -d sample-repo/.git ] || { git -C sample-repo checkout -- . && git -C sample-repo clean -fd; }; } \
	  && rm -rf sample-repo expected-issues.json
# endregion snippet:make-clean-target

PYTHON_MIN ?= 3.12
VENV_PYTHON ?= python3

check-python: ## Verify $(PYTHON) is at least Python $(PYTHON_MIN)
	@command -v "$(PYTHON)" >/dev/null 2>&1 \
	  || { echo "error: $(PYTHON) not found; need Python >= $(PYTHON_MIN). Fix: uv venv --clear --python 3.12 && uv pip install -r requirements-dev.txt" >&2; exit 1; }
	@$(PYTHON) -c 'import sys; req = tuple(map(int, "$(PYTHON_MIN)".split("."))); v = sys.version_info[:2]; \
	  sys.exit(0 if v >= req else "error: %s (%s) is Python %d.%d, need >= $(PYTHON_MIN). Fix: uv venv --clear --python 3.12 && uv pip install -r requirements-dev.txt" % (sys.executable, "$(PYTHON)", v[0], v[1]))'

venv: ## Create .venv with the pinned dev tools
	@if command -v uv >/dev/null 2>&1; then \
	  uv venv --clear --python 3.12 && uv pip install -r requirements-dev.txt; \
	else \
	  $(MAKE) --no-print-directory check-python PYTHON="$(VENV_PYTHON)" \
	    && "$(VENV_PYTHON)" -m venv .venv \
	    && .venv/bin/pip install -r requirements-dev.txt; \
	fi

lint: check-python ## Ruff lint and format check
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

test: check-python ## Offline unit tests (no Kiro account, no network)
	$(PYTHON) -m pytest

security: check-python ## Static security scan and dependency audit
	$(PYTHON) -m bandit -q -c pyproject.toml -r scripts
	$(PYTHON) -m pip_audit --local

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed 's/:.*## /\t/' | sort

.PHONY: setup check-gateway seed install-skill bot-export check-captures verify-report log-credits check-credits-log check-boundary clean check-python venv lint test security help
