CXX ?= c++
CXXFLAGS ?= -O3 -std=c++20 -Wall -Wextra -Wpedantic
PYTHON ?= python3
LEAN ?= lean
TECTONIC ?= tectonic
JOBS ?= 2
PARTS ?= 128
SPLIT ?= 2
REPLAY_FLAGS = --jobs $(JOBS) --parts $(PARTS) --split $(SPLIT) --resume

.PHONY: all check tests lean paper figures gallery replay replay-search replay-rows

all: build/search build/rows

build/search: code/search.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

build/rows: checks/rows.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

tests: all
	$(PYTHON) checks/test.py

check: tests
	$(PYTHON) checks/census.py
	$(PYTHON) checks/witness.py witnesses/n13-a.json witnesses/n13-b.json
	$(PYTHON) checks/lean_input.py --check
	$(PYTHON) checks/verify.py
	$(PYTHON) checks/row_audit.py
	$(PYTHON) code/paper_counts.py --check
	$(PYTHON) code/gallery.py --check

lean:
	$(PYTHON) checks/lean_input.py --check
	$(LEAN) -DwarningAsError=true checks/Upper.lean

figures:
	$(PYTHON) code/draw.py

gallery:
	$(PYTHON) code/gallery.py

paper:
	$(PYTHON) code/paper_counts.py
	mkdir -p build/typeset
	cd paper && $(TECTONIC) --outdir ../build/typeset side13.tex
	cd paper && $(TECTONIC) --outdir ../build/typeset side13-zh.tex
	cp build/typeset/side13.pdf build/typeset/side13-zh.pdf paper/

# Each replay checks full record equality. The cache lives under build/.
replay: replay-search replay-rows

replay-search: build/search
	$(PYTHON) code/reproduce.py benchmarks --engine search $(REPLAY_FLAGS)
	$(PYTHON) code/reproduce.py orbits --engine search $(REPLAY_FLAGS)
	$(PYTHON) code/reproduce.py lower --engine search $(REPLAY_FLAGS)

replay-rows: build/rows
	$(PYTHON) code/reproduce.py benchmarks --engine rows $(REPLAY_FLAGS)
	$(PYTHON) code/reproduce.py orbits --engine rows $(REPLAY_FLAGS)
	$(PYTHON) checks/row_audit.py --replay --jobs $(JOBS) --resume

.PHONY: full-rows
full-rows: build/rows
	$(PYTHON) code/reproduce.py lower --engine rows $(REPLAY_FLAGS)

.PHONY: audit
build/support-early: audit/support-early.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

build/support-cache: audit/support-cache.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

build/rows-early: audit/rows-early.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

audit: all build/support-early build/support-cache build/rows-early
	$(PYTHON) audit/compare.py
