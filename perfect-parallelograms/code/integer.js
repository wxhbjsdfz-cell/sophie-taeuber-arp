/* Integer implementation of Sections 1–3. See data/SEED-LICENSE.txt. */
"use strict";
const Tiles = (() => {
  function need(ok, message) {
    if (!ok) throw new Error(message);
  }
  function gcd(x, y) {
    while (y) [x, y] = [y, x % y];
    return x;
  }
  function div(x, y) {
    need(x % y === 0n, "Nonintegral step");
    return x / y;
  }
  function plan(k, data) {
    need(Number.isSafeInteger(k) && k >= 51, "Invalid k");
    if (k < 117) return data.small[k - 51];
    if (k % 2 === 0) {
      const z = (k === 412 || k === 414) ? 20 : 0;
      return [27, 29, 31].map(a => [a + z, k - a - z]);
    }
    const z = (k === 449 || k === 451 || (781 <= k && k <= 1521)) ? 20 : 0;
    return [[27,37],[31,35],[29,39]].map(([a,b]) => [a + z, b + z, k - a - b - 2*z]);
  }
  function create(k, data, flips = 0n) {
    const columns = plan(k, data);
    let lcm = 1n;
    const K = BigInt(k), base = 4435200n;
    for (let i = 2n; i <= K; i++) lcm = lcm / gcd(lcm, i) * i;
    const grid = base * K * (1n << K) * lcm * lcm;
    let divisor = grid;
    function rect(x, y, w, h) {
      // The common divisor of all lengths divides every translated offset.
      divisor = gcd(gcd(divisor, w), h);
      return [x, y, w, h];
    }
    const squares = columns.map(parts => {
      const pieces = [];
      let start = 0n;
      for (const label of parts) {
        const count = BigInt(Math.abs(label));
        const full = div(grid * count, K);
        let W = full, H = grid, x0 = start, y0 = 0n, tr = label > 0;
        for (let j = count; j > 24n; j--) {
          const side = flips & 1n;
          flips >>= 1n;
          if (tr) {
            const strip = div(H, j);
            H -= strip;
            pieces.push(rect(x0, side ? y0 : y0 + H, W, strip));
            if (side) y0 += strip;
          } else {
            const strip = div(W, j);
            W -= strip;
            pieces.push(rect(side ? x0 : x0 + W, y0, strip, H));
            if (side) x0 += strip;
          }
          tr = !tr;
        }
        const sx = div(W, base), sy = div(H, base);
        for (const row of data.seed) {
          let [x, y, w, h] = row.map(BigInt);
          if (tr) [x, y, w, h] = [y, x, h, w];
          pieces.push(rect(x0 + x * sx, y0 + y * sy, w * sx, h * sy));
        }
        start += full;
      }
      need(start === grid, "Columns do not close");
      return pieces;
    });
    need(flips === 0n, "Flip index out of range");
    const side = div(grid, divisor);
    for (const board of squares)
      for (const r of board)
        for (let i = 0; i < 4; i++) r[i] = div(r[i], divisor);
    return {k, side, columns, triangle_area: div(2n * side * side, K), squares};
  }
  function check(cert) {
    const {k, side: n, squares, triangle_area: area} = cert;
    const seen = new Set();
    need(n > 0n && squares.length === 3 && area * BigInt(k) === 2n * n * n, "Grid size");
    for (const board of squares) {
      need(board.length === k, "Tile count");
      const events = [];
      for (const r of board) {
        const [x,y,w,h] = r;
        need(w > 0n && h > 0n && x >= 0n && y >= 0n && x+w <= n && y+h <= n, "Bounds");
        need(2n*w*h === area, "Area");
        // Equal products make the smaller side a complete key.
        const key = w < h ? w : h;
        need(!seen.has(key), "Repeated shape");
        seen.add(key);
        events.push([x,1,r,y,y+h], [x+w,-1,r]);
      }
      events.sort((a,b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1]-b[1]);
      const active = new Map();
      for (const [x, sign, rect, low, high] of events) {
        if (sign === -1) need(active.delete(rect), "Event order");
        else {
          for (const other of active.values())
            need(high <= other[0] || low >= other[1], "Overlap");
          active.set(rect, [low, high]);
        }
      }
      need(!active.size, "Sweep incomplete");
    }
    return seen.size;
  }
  function json(cert) {
    // A bare decimal string in the JSON file avoids rounding through Number.
    const {k, side, columns, triangle_area, squares} = cert;
    const rows = squares.map(board => "[" + board.map(r => "[" + r.join(",") + "]").join(",") + "]");
    return '{"k":'+k+',"side":'+side+',"columns":'+JSON.stringify(columns)+
           ',"triangle_area":'+triangle_area+',"squares":['+rows.join(",")+']}\n';
  }
  return {create, plan, check, json};
})();
if (typeof module !== "undefined" && module.exports) module.exports = Tiles;
