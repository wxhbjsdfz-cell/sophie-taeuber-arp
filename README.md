# 正六边形的非全等凸分割

在单位三角格上切分正六边形，要求每块都是凸多边形，任意两块都不全等。以单位三角形的个数计面积。这里研究两个问题，一个固定六边形的边长，另一个指定分块数量。

| 问题目录 | 主要结论 | 论文 |
|---|---|---|
| [A403341](A403341/) | 边长 13 的最小面积差为 **5** | [中文](A403341/paper/side13-zh.pdf) · [English](A403341/paper/side13.pdf) |
| [perfect-parallelograms](perfect-parallelograms/) | 对每个 $k\ge51$，某个整数边长的正六边形能分成 **$3k$ 个等面积、两两不全等的平行四边形** | [中文](perfect-parallelograms/paper/perfect-zh.pdf) · [English](perfect-parallelograms/paper/perfect.pdf) |

## 固定边长为 13

下图的两种切法都达到最优值。红线标出两者的差异。在至多 13 块的限制下，合并旋转和镜像后恰有这两类。**面积差的下界没有块数限制。** 下界由第一套程序完整穷举，第二套程序独立排除了 65 个区间中的 64 个，并抽查余下区间的 48 个分支。两份上界构造均通过 Lean 整数核验。

![边长 13 的两种最优切法](A403341/figures/side13.png)

[证明、搜索记录与复算](A403341/) · [离线交互图册](A403341/gallery.html) · [原始问题](https://oeis.org/A403341)

[2026 年 12 月 10 日的 OEIS 记录](https://github.com/oeis/oeisdata/blob/a127d46de33c653c365bc87c6eea87620fd4dba7/seq/A403/A403341.seq)标有待审核状态，列出前 12 项，并说明边长 13 的计算尚未完成。项目也复算了前 12 项的全部最优等价类。

## 指定块数，允许选择边长

如果要求所有块都是平行四边形，且面积完全相等，块数必须是 3 的倍数。**从 153 块开始，每个 3 的倍数都可实现。** 这里的边长可以随块数变化。

<p align="center"><img src="perfect-parallelograms/figures/hex-k53.png" alt="159 个面积完全相等的不同平行四边形" width="475"></p>

[构造、证明与复算](perfect-parallelograms/) · [离线交互演示](perfect-parallelograms/explorer.html) · [153 块坐标](perfect-parallelograms/data/hex-k51.json) · [159 块坐标](perfect-parallelograms/data/hex-k53.json)

[Érika Roldán 的预印本](https://arxiv.org/abs/2612.12915v1)提出完美分割的存在性问题。允许一般凸块时，已有 [32 块构造](https://github.com/FlareZ123/sniper/blob/867643069d9c389db74d6753e8100f69f711cf66/problems/sophie-taeuber-arp-perfect-partitions/im-results/perfect-32-piece-agent113.md)。第二篇研究平行四边形的指定块数和同一边长上形状不重复的多组切法，引用了已有的三正方形转化与 24 块正方形分割。

## English

The [side-13 paper](A403341/paper/side13.pdf) gives a computer-assisted proof that the minimum area spread is **5**. The [second paper](perfect-parallelograms/paper/perfect.pdf) constructs perfect partitions into exactly $3k$ lattice parallelograms for every integer $k\ge51$ on a suitable side. It also gives $(1/2-o(1))k$ perfect tilings of one square into $k$ rectangles each with no shared shape anywhere in the family. Each directory contains its own proof, source code, checks, data and reproduction instructions.

两份研究均由 OpenAI Codex 辅助完成，未经同行评审，不主张优先权。所有边长上的最小面积差是否一致有界，仍未由本项目解决。

These AI-assisted research preprints have not been peer-reviewed. No priority claim is made. The uniform boundedness question over all side lengths remains outside these results.
