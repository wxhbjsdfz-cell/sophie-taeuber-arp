#!/usr/bin/env python3
"""Compare the browser's BigInt implementation with the Python fraction builder."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'code'))
from construct import build  # noqa: E402
from explorer import payload  # noqa: E402

NODE = r"""
const fs = require("node:fs");
const crypto = require("node:crypto");
const T = require("./code/integer.js");
const {data,cases} = JSON.parse(fs.readFileSync(0, "utf8"));
for(const [k, bits, expected] of cases) {
  const c = T.create(k, data, BigInt(bits));
  if (T.check(c) !== 3*k) throw new Error("Incomplete tiling");
  const digest = crypto.createHash("sha256").update(T.json(c)).digest("hex");
  if(digest !== expected) throw new Error("Disagreement at k="+k);
}
function reject(update) {
  const c = T.create(51,data);
  update(c);
  let rejected = false;
  try { T.check(c); } catch (error) { rejected = true; }
  if (!rejected) throw new Error("Expected rejection");
}
reject(c=>{ c.squares[1] = c.squares[0]; });
reject(c=>{ c.squares[0][0][0] += c.side; });
reject(c=>{ c.triangle_area += 1n; });
reject(c=>{ c.squares[0][0][0] = c.squares[0][0][1] = 0n;
            c.squares[0][1][0] = c.squares[0][1][1] = 0n; });
console.log("Browser and Python coordinates agree in "+cases.length+" cases. Four invalid inputs rejected.");
"""


def cases():
    trials = [(k,0) for k in range(51,119)]
    trials += [(k,0) for k in (412,414,449,451,779,781,1521,1523,1601)]
    trials += [(51,1),(53,8191),(118,3317),(451,234567891)]
    for k, flip in trials:
        data = build(k,flips=flip)
        raw = json.dumps(data,separators=(',', ':'))+'\n'
        yield (k, str(flip), hashlib.sha256(raw.encode('ascii')).hexdigest())


if __name__ == '__main__':
    args = json.dumps(dict(data=payload(), cases=list(cases())))
    subprocess.run(['node','-e',NODE], cwd=ROOT, input=args, text=True, check=True)
