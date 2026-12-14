# OEIS A403341 · 边长 13 的 Sophie Taeuber-Arp 数

[中文论文 PDF](paper/side13-zh.pdf) · [English preprint PDF](paper/side13.pdf) · [LaTeX](paper/) · [交互图册](gallery.html) · [English reproduction guide](#reproduction)

## 结果

边长为 13 的正六边形含 1,014 个单位三角形。把它沿三角格线分成至少两块，要求每块凸，任意两块在平移、旋转或镜像后都不能完全重合。我们得到

$$S_{\triangle}(13)=5.$$

**上界。** 两个显式分割都用 13 块，面积为 75、75、76、76、77、78、79、79、79、80、80、80、80。右侧梯形内仅一条切口不同。

![A and B, two optimal 13-piece partitions](figures/side13.png)

**下界。** 如果面积差不超过 4，取最小面积为整数 $a$，每块面积都在 $[a,a+4]$ 内。枚举允许的形状后，只有 65 个区间通过总面积检验。其中 11 个无法实际取到最小面积 $a$。第一套程序对其余 54 个区间作完整搜索，合计访问 **35,364,821,158 个节点**，没有找到分割。下界没有预设块数。最费时的是 $a=44$，共有 42 种候选面积重数向量，每一种均需 22 块。

**最优分割的数量。** 在边长 13、至多 13 块、面积差至多 5 的条件下，两个程序分别在关闭对称性筛选时找到了全部 24 种摆法。按整图旋转与镜像合并，恰有上图两类。这也说明达到全局最优值至少要用 13 块。尚未统计使用更多块的全部最优分割。

| 边长 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 最优面积差 | 2 | 4 | 3 | 4 | 3 | 4 | 4 | 4 | 5 | 4 | 3 | 2 | **5** |
| 分割等价类数 | 1 | 20 | 9 | 8 | 1 | 32 | 3 | 2 | 143 | 14 | 1 | 1 | **2**（至多 13 块） |

两套程序都复算了前 12 项和对应的全部最优分割，并逐个核对了规范化后的代表。下载仓库后，用浏览器打开 [gallery.html](gallery.html) 可离线查看 237 个代表，点选分块，切换三角网格，导出 SVG。论文另给出任意边长下可用形状数和摆放数的精确公式。

## 来源与可信范围

- [Roldán, arXiv:2612.12915v1](https://arxiv.org/abs/2612.12915v1) 的定义 1.1 给出问题，第 9 节和附录 A 说明计算结果与搜索范围。参见[原作者的项目](https://github.com/ErikaRoldanRoa/sophie-taeuber-arp-problem)。
- [OEIS A403341](https://oeis.org/A403341) 的[第 9 版](https://github.com/oeis/oeisdata/blob/a127d46de33c653c365bc87c6eea87620fd4dba7/seq/A403/A403341.seq)列出了前 12 项，明确记载边长 13 尚未算完。当时条目仍待审核。
- 本项目的下界是计算机辅助证明。第二程序对面积差至多 3 的情况做了完整检验，对面积差至多 4 的 65 个区间独立排除了其中 64 个，对 $a=44$ 抽查了 384 个分支中的 48 个。该区间的完整排除依赖第一程序。
- Lean 只核验两个显式构造的有限整数命题。几何论证、穷举程序和完备性论证见正文和源码。本文由 OpenAI Codex 辅助完成，尚未同行评审，不主张优先权，也未解决对所有边长的统一有界性问题。

## Reproduction

Work in this directory. Use Python 3.10 or newer, a C++20 compiler and Make. The core checks use the Python standard library. The reference environment used Python 3.13.7, Apple Clang 21 and Lean 4.33.1 on arm64. The commands do not require a GPU.

~~~sh
cd A403341
make check
make lean
~~~

The quick check rebuilds both executables, compares the entire area histogram for every side with the closed-form inventory, exercises small searches with and without symmetry, checks negative cases and verifies every published witness by explicit unit faces. It checks the logs for consistency. **Only a search replay re-establishes exhaustion.** Lean is optional and uses only its standard library. Its ten theorems check positivity, shape data, coverage, areas and defect on the two lists by kernel reduction. The translation to the geometric problem is in the paper.

To inspect the upper bound alone, no compiler or packages are needed.

~~~sh
python3 checks/witness.py witnesses/n13-a.json witnesses/n13-b.json
python3 checks/census.py --window 13 4
~~~

### Replay the computations

~~~sh
make
python3 code/reproduce.py orbits --engine search --n 3
python3 code/reproduce.py orbits --engine rows --n 13 --jobs 2 --resume
python3 code/reproduce.py lower --engine search --jobs 4 --parts 128 --split 2 --resume
~~~

The final command is the full side-13 lower proof. Expect hours of CPU time. Adjust the worker count to the available power and memory. Each completed job can be reused from the local cache keyed by binary hash. A killed or node-limited job cannot be counted as an exclusion. Use a clean build directory for a replay with no cached results.

| Command | Scope |
|---|---|
| `make replay-search JOBS=4` | Smaller-defect benchmarks on sides 1–12, all reported orbit censuses, full exclusion at side 13 |
| `make replay-rows JOBS=4` | Benchmarks, all orbit censuses and the documented second-program checks |
| `make full-rows JOBS=4` | Additional complete second search, including the entire 44–48 window, with output under `build/replay/` |
| `make replay JOBS=4` | Both documented runs, in sequence |
| `make figures` | Recreate the figures with Matplotlib, tested on 3.11.2 |
| `make paper` | Rebuild the two PDFs from the included figures using Tectonic 0.17.0 |
| `make gallery` | Rebuild the standalone bilingual gallery |

### How to read the proof files

- [code/search.cpp](code/search.cpp) generates clipped parallelograms and tests separation by support inequalities. [checks/rows.cpp](checks/rows.cpp) generates closed walks and tests packed rows of unit faces. Both use integer geometry and the corner lemma. They were developed in the same project.
- [code/reproduce.py](code/reproduce.py) validates every job before merging its output. Each window uses its exact minimum. The area-only comparison in the initial list can include windows failing that requirement. Those have zero geometric nodes. Stored counts are deterministic, independent of job order. They include one root per nonempty window and count shared prefixes once.
- [results/lower-search.json](results/lower-search.json) contains one summary per window and node counts by depth. [results/parts-search.jsonl](results/parts-search.jsonl) contains all 256 root residues at minimum 44. Residues 166 through 255 visit only the root. Some runs used [archived development builds](audit/) with the same pivot order and different caching or diagnostic output. The release replay compares the merged counts, including every depth. The `--fresh` flag on the support binary disables domain reuse.
- [results/cross-rows.jsonl](results/cross-rows.jsonl) covers 43 complete windows at $D=3$, 64 at $D=4$ and a sample at $D=4,a=44$. The sample uses residues 0–15 and 64–95 modulo 384 at depth 2. [checks/row_audit.py](checks/row_audit.py) treats this explicitly as a partial cross-check. It uses 64 root residues at $a=47$.
- The files named `benchmarks-*` record the exclusion of defects below the reported optima at sides 1–12. `orbits-*` record the enumeration at the optima and the restricted side-13 run. Raw numbers of representatives left by symmetry pruning may differ. [results/representatives.json](results/representatives.json) lists a common canonical representative per board orbit. In side-13 raw mode both programs return all twelve images of each of the two representatives.
- A support list $(h_0,\ldots,h_5)$ specifies the six upper bounds on $(x,x+y,y,-x,-x-y,-y)$ in centered lattice coordinates. The labeled [witnesses](witnesses/) have the same order and orientation as the figure. The full orbit file uses the lexicographically least board orientation.

### A single job

~~~sh
build/search 13 4 --list
build/search 13 4 --a 44 --part 42 256
build/rows 13 4 --a 47 --part 34 64
build/search 3 3 --a 6 --enumerate --no-symmetry
build/rows 3 3 --a 6 --enumerate --raw
~~~

The positional arguments are side and defect bound. The optional exact minimum follows `--a`. By default the program stops on the first partition. Enumeration emits every surviving cover and a final count. A split assigns candidate number $i$ at depth $L$ to residue $i\bmod K$ in order of traversal. Every prefix through depth $L$ is traversed identically. Depth 0 means the initial choice. Indexing starts at zero.
