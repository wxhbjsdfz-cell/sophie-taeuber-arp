# 正六边形的非全等凸分割

**边长 13 的 Sophie Taeuber-Arp 数为 5。** 沿三角格线切分正六边形，每块都要凸，任意两块都不能全等。用单位三角形的个数计面积，最大块和最小块至少相差 5。下图的两种分割都达到这个下界。

[中文论文](A403341/paper/side13-zh.pdf) · [English paper](A403341/paper/side13.pdf) · [证明与复算](A403341/) · [交互图册](A403341/gallery.html)

![两种面积差为 5 的切法，红线标出两者的差异](A403341/figures/side13.png)

## 研究问题

| 目录 | 结论 | 验证范围 |
|---|---|---|
| [A403341](A403341/) | 补出边长 13 的值。边长 8 至 12 的最优分割分别有 2、143、14、1、1 类 | 两份构造通过 Lean 核验。下界由 C++ 完整搜索和第二程序的交叉检查支持 |

问题来自 Érika Roldán 的[预印本](https://arxiv.org/abs/2612.12915v1)和 [OEIS A403341](https://oeis.org/A403341)。[2026 年 12 月 10 日的 OEIS 记录](https://github.com/oeis/oeisdata/blob/a127d46de33c653c365bc87c6eea87620fd4dba7/seq/A403/A403341.seq)标有未审核状态，列出前 12 项，并说明边长 13 的计算尚未完成。

## English

For the regular triangular-lattice hexagon of side 13, the least area spread among partitions into at least two pairwise noncongruent convex polyiamonds is **5**. The [side-13 directory](A403341/) contains the proof, sources, run records, both constructions and reproduction instructions. The two illustrated partitions exhaust the optimum **with at most 13 pieces**. The lower bound has no piece limit.

These are AI-assisted research preprints prepared with OpenAI Codex. They have not been peer-reviewed. No priority claim is made. The question of a uniform bound over all side lengths remains outside these results.
