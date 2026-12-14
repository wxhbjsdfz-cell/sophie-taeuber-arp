# Development sources for audit

The publication uses one general support program and one general face-row program. Several long jobs were started while the code was being developed. These three source snapshots preserve the earlier implementations. Use the main [replay guide](../README.md#reproduction) for a new run.

The support tree for the 44–48 area window uses the following partition into root residues.

| Residue modulo 256 | Implementation |
|---|---|
| 0, 41–165 | [support-early.cpp](support-early.cpp) |
| 1–40 | [support-cache.cpp](support-cache.cpp) |
| 166–255 | [release search](../code/search.cpp), root only |

The earlier support build also supplies the run for minimum 47. The two early support builds agree on the order of candidates. For the 44–48 window there are 181 templates, with all acute templates in one 64-bit word. The cached build is specialized to this case. Its candidate buffers have explicit size checks. Both versions visit newly changed vertices before unchanged ones, test one-sector runs before two-sector runs and keep the first minimizer. The support release recomputes exact counts, allows variable mask sizes and can disable reuse. The early count cutoff at the current best plus 64 cannot change the choice in a one-word acute case, since an end swap can reduce the count by at most 64.

[rows-early.cpp](rows-early.cpp) preserves the original packed-row search used for the smaller defect and the root split at minimum 47. The release checks isolated sectors first for early rejection but breaks ties in the original order. Shape generation, row tests and the complete orbit enumeration are documented in the paper.

To compare a few inexpensive residues, run the following in the problem directory.

~~~sh
make audit
~~~

For example, the second command below reproduces the count for residue 42. A single line reports the depth histogram and completion status.

~~~sh
make build/support-early
build/support-early 13 4 --a 44 --part 42 256
~~~

The main [shard log](../results/parts-search.jsonl) lists every residue. In all cases a stopping limit is an incomplete computation. The recorded bounds use no limited jobs.
