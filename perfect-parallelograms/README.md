# 指定块数的正六边形等面积分割

[中文论文 PDF](paper/perfect-zh.pdf) · [English paper PDF](paper/perfect.pdf) · [LaTeX](paper/) · [整数坐标](data/) · [离线演示](explorer.html) · [复算说明](#reproduction)

沿三角格线把正六边形分成面积相同、两两不全等的平行四边形。即使允许旋转和镜像，也找不到两个相同的块。

**块数必须是 3 的倍数。从 153 开始，每个 3 的倍数都可以实现。** 更准确地说，对每个整数 $k\ge51$，都能找到某个整数边长 $n$，把正六边形分成恰好 $3k$ 块，每块恰含 $2n^2/k$ 个单位三角形。边长可取 $n\le\exp(O(k))$。定理允许边长随块数变化。小于 153 块的情况未完全分类。

<p align="center"><img src="figures/hex-k53.png" alt="159 个两两不全等、等面积的平行四边形" width="520"></p>

上图取 $k=53$。下图的三个正方形各分为 53 块，映射到上图的三个菱形。所有矩形面积相等。**跨越不同正方形也不能重复任何无序长宽对。** 这正是从一张完美正方形分割走到一整张完美六边形分割时需要解决的问题。

![三个正方形各有 53 个矩形，颜色与上面的菱形一一对应](figures/boards-k53.png)

| 块数 | 本例边长 $n$ | 整数坐标 | 可缩放图 |
|---:|---:|---|---|
| 153 | 20,797,335,616,539,201,551,424,552,960,000 | [k=51](data/hex-k51.json) | [SVG](figures/hex-k51.svg) |
| 159 | 372,202,871,040,000 | [k=53](data/hex-k53.json) | [SVG](figures/hex-k53.svg) |

## 交互查看

下载仓库后直接用浏览器打开 [explorer.html](explorer.html)。可输入 51 到 1601 之间的任意整数 $k$，切换六边形和正方形，放大所选块，调整条带摆放并导出 SVG 或完整整数坐标。点击某块即可同时看到它在两幅图中的位置。展开页面下方的核验说明可取得当前摆法的 Python 复算命令。演示范围是界面选择，一般定理适用于所有 $k\ge51$。

## 一族切法有多大

把每张正方形切成 $k$ 个等面积矩形。要求所有切法采用同一整数边长，合并后任何矩形形状都只出现一次。论文第 2 节从同一张 24 块分割出发，定义了允许转置、分列和调整条带方向的构造。设这种构造下可选的切法数最大为 $q(k)$。我们证明

$$\lim_{k\to\infty}\frac{q(k)}{k}=\frac12,\qquad q(p)=\frac{p-55}{2}\quad\text{对每个素数 }p>770.$$

上界限于这类构造。下表每行是实际给出的切法数。取任意三张就能得到六边形。若每张只用一次，最后一列是得到的六边形数。

| 每张矩形数 | 正方形切法 | 不同矩形合计 | 形状互不重复的六边形 |
|---:|---:|---:|---:|
| 1,000 | [447](data/family-k1000.json) | 447,000 | 149 |
| 1,001 | [463](data/family-k1001.json) | 463,463 | 154 |
| 1,009 | [477](data/family-k1009.json) | 481,293 | 159 |

## 问题来源与贡献

- [Roldán，问题 10.1](https://arxiv.org/abs/2612.12915v1) 询问一般凸块的完美分割是否存在。已有 [32 块构造](https://github.com/FlareZ123/sniper/blob/867643069d9c389db74d6753e8100f69f711cf66/problems/sophie-taeuber-arp-perfect-partitions/im-results/perfect-32-piece-agent113.md) 和[三张正方形的等价转化](https://github.com/FlareZ123/sniper/blob/867643069d9c389db74d6753e8100f69f711cf66/problems/sophie-taeuber-arp-perfect-partitions/im-results/strip-barrier-agent115.md)。本文研究全部使用平行四边形时的指定块数和可同时使用的正方形切法数。
- [platers 等人的起始分割](https://github.com/platers/mondrian-problem/blob/9d2c7c69972b861fa1f1e8fc67d01ccae348d052/perfect/solution24.csv)与[递推操作](https://github.com/platers/mondrian-problem/blob/9d2c7c69972b861fa1f1e8fc67d01ccae348d052/perfect/AllCounts.md)用于单张正方形。本项目证明递推宽度表之间只有五对交集，再控制长宽交换时的重复。第 4 至 6 节处理宽度，第 7 至 8 节处理旋转。
- 完整证明包含有限计算。模运算只用来证明两个数**不同**，需要证明相等的五处另给有理数等式。Lean 核验起始正方形、两份示例共六张正方形及各自的全局不重复性。一般几何和渐近论证见正文。

## Reproduction

For every integer $k\ge51$ there is a triangular-lattice regular hexagon tiled by exactly $3k$ pairwise noncongruent parallelograms of the same area. The side may depend on $k$. We also construct $(1/2-o(1))k$ tilings of one common integer square, each using $k$ equal-area rectangles, with every shape distinct across the entire collection. The exact prime-count formula above refers only to the signed column model in the paper.

Run these commands from this directory. The main checks need Python 3.10 or newer and the standard library. The finite classification stores about 2.4 million entries at a time.

~~~sh
make check
make recipes
make lean
~~~

- [check.py](checks/check.py) checks integer areas, square coverage, a sweep for overlaps and all pairwise separating lines in the two hexagon examples. It imports no generator.
- [finite.py](checks/finite.py) verifies the program's 1,549 triples for $51\le k<1600$ from the ordinary width and height recurrence. The printed proof uses explicit small plans for $51\le k\le116$ and a uniform construction from 117. [tests.py](checks/tests.py) constructs both sets of small plans in exact coordinates and exercises the changes of formula.
- [intersections.py](checks/intersections.py) checks 4,803,174 widths at labels 24 through 3099. The proof for every larger label is in Sections 5 and 6. [families.py](checks/families.py) independently checks the three compact families modulo $2^{89}-1$ by descending through the strips.
- [recipes.py](code/recipes.py) searches for a small common side among a restricted set of one- and two-column plans. The resulting [table](data/recipes.csv) gives 66 alternatives to the short formulas in Section 3. No claim of a globally minimal side is made.
- [Examples.lean](checks/Examples.lean) has nine kernel checks with no axioms, tested with Lean 4.33.1 and its standard library. The optional Lean target first compares the embedded data to the integer certificates. The geometry and general results are mathematical proofs in the paper.
- The optional targets **make figures** and **make paper** use Matplotlib 3.11.2 and Tectonic 0.17.0 respectively. The latter writes both preprints under **build/typeset**.

### Offline explorer

Open [explorer.html](explorer.html) in a browser after downloading the repository. It constructs each tiling locally with [JavaScript BigInt](code/integer.js), starting from the universal grid in equation (2) and removing the common divisor. Select a piece, zoom in, follow it between a square and the hexagon, rearrange strips and download exact JSON or SVG. Numbers are rounded only for drawing and compact display. The expandable panel shows the exact values and a matching Python command.

Run **make explorer** to regenerate the standalone HTML. The optional **make explorer-test** target uses Node.js (tested with 24.22.3) to compare 81 complete coordinate files with the Python fraction-based algorithm by SHA-256 and test four bad inputs.

### Generate and check a hexagon

~~~sh
python3 code/construct.py 53 --out build/k53.json
python3 checks/check.py build/k53.json
python3 code/construct.py 117 --flips 0b1011 --out build/alternate.json
python3 checks/check.py build/alternate.json
python3 code/construct.py 1000000 --plan
~~~

The optional flip mask starts at the outermost strip of the first column, least significant bit first. A set bit places the strip at the other end of the current rectangle. For large counts use the plan alone. Full coordinates may have thousands of digits. The checker accepts **--large-integers** for locally produced large certificates and **--squares-only** to skip the quadratic polygon check.

The full JSON uses **[x, y, width, height]** on a square of integer side **side**. Use arbitrary-precision integers. The projection uses axial lattice vectors $(1,0),(-1,1),(0,-1)$ and their three cyclic pairs. In each square map the corner $(x,y)$ to $x u+y v$ for that pair. The value **triangle_area** counts elementary triangles per piece.

### Generate multiple disjoint layouts

~~~sh
python3 code/family.py 1009 --out build/plans.json
python3 code/construct.py 1009 --family build/plans.json --take 0 1 2 --out build/triple.json
python3 checks/check.py build/triple.json --squares-only
python3 code/family.py 91 --exact
~~~

[family.py](code/family.py) considers each complementary pair and a final single column. Its default residue test can discard a valid plan but cannot admit a repeated shape. The optional exact mode uses fractions. The compact files store column plans, enough to reconstruct every tile. Coordinates for different subsets may use different minimal common denominators. Formula (2) gives a single grid for the entire collection.

### Credits and status

The original [seed file](data/seed24.csv) is reproduced unmodified from [platers/mondrian-problem at 9d2c7c6](https://github.com/platers/mondrian-problem/blob/9d2c7c69972b861fa1f1e8fc67d01ccae348d052/NOTICE.md), under the [included MIT license](data/SEED-LICENSE.txt). Its SHA-256 is **8a258cfc2bcc0c3e69dd5536c17932b7617fa350895151f9bfcd5b88bacd9184**. The examples, figures and Lean input incorporate this seed. Other sources are linked above and in the papers.

This work was prepared with OpenAI Codex. The preprints have not been peer-reviewed. No priority claim is made. This does not decide the least count or least side, or Roldán's uniform boundedness question.
