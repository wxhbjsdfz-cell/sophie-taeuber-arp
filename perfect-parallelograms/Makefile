PYTHON ?= python3
LEAN ?= lean
TECTONIC ?= tectonic

.PHONY: check lean figures paper recipes explorer explorer-test
check:
	$(PYTHON) checks/check.py
	$(PYTHON) checks/lean_input.py --check
	$(PYTHON) checks/finite.py
	$(PYTHON) checks/intersections.py
	$(PYTHON) checks/families.py
	$(PYTHON) checks/tests.py
	$(PYTHON) checks/paper.py
	$(PYTHON) code/explorer.py --check

lean:
	$(PYTHON) checks/lean_input.py --check
	$(LEAN) --error=hasSorry checks/Examples.lean

recipes:
	mkdir -p build
	$(PYTHON) code/recipes.py --out build/recipes.csv
	cmp data/recipes.csv build/recipes.csv

figures:
	$(PYTHON) code/draw.py

paper:
	mkdir -p build/typeset
	cd paper && $(TECTONIC) --keep-logs --outdir ../build/typeset perfect.tex
	cd paper && $(TECTONIC) --keep-logs --outdir ../build/typeset perfect-zh.tex

explorer:
	$(PYTHON) code/explorer.py

explorer-test:
	$(PYTHON) code/explorer.py --check
	$(PYTHON) checks/explorer.py
