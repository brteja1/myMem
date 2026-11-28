.DEFAULT_GOAL := help

PYTHON ?= python3
SKILLS_DIR ?= $(HOME)/.agents/skills
export PYTHON SKILLS_DIR EXPORT

.PHONY: help install uninstall

help:
	@echo 'make install    Install or refresh mymem (default: ~/.agents/skills)'
	@echo 'make uninstall  Remove the installed mymem skill'
	@echo 'make uninstall EXPORT=/path/to/backup.zip  Export the KB first'
	@echo 'Overrides: SKILLS_DIR=/path/to/skills PYTHON=python3'

install:
	"$$PYTHON" scripts/install.py --destination "$$SKILLS_DIR" --update

uninstall:
	@if [ -n "$$EXPORT" ]; then set -- --export "$$EXPORT"; fi; \
	"$$PYTHON" scripts/install.py --destination "$$SKILLS_DIR" --uninstall "$$@"
