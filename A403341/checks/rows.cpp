// Independent enumerator: closed boundary walks and packed rows of unit faces.
// Neither the template catalog nor the intersection test uses search.cpp.
#include <algorithm>
#include <array>
#include <bit>
#include <bitset>
#include <cassert>
#include <cstdint>
#include <compare>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <map>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

namespace rows {
using namespace std;
using U = uint64_t;
constexpr int SIDE = 15, R = 2 * SIDE, P = R + 1, CELLS = 6 * SIDE * SIDE;
constexpr int MAX_BITS = 2048, B = MAX_BITS / 64, MAX_D = 5, M = 1 << (MAX_D + 1);
constexpr U EVEN = 0x5555555555555555ULL;
void ensure(bool ok, const char* message) {
    if (!ok)
        throw logic_error(message);
}
struct Point {
    int x, y;
    auto operator<=>(const Point&) const = default;
    Point operator+(Point b) const { return {x + b.x, y + b.y}; }
    Point operator-(Point b) const { return {x - b.x, y - b.y}; }
    Point times(int t) const { return {x * t, y * t}; }
    Point rot() const { return {-y, x + y}; }
    Point inverse() const { return {x + y, -x}; }
    int norm() const { return max({abs(x), abs(y), abs(x + y)}); }
};
constexpr Point DIR[] = {{1, 0}, {0, 1}, {-1, 1}, {-1, 0}, {0, -1}, {1, -1}, {1, 0}, {0, 1}};
int det(Point a, Point b) {
    return a.x * b.y - a.y * b.x;
}
int third(int a) {
    return a < 0 ? (a - 2) / 3 : a / 3;
}
using Lengths = array<int, 6>;
using Polygon = vector<Point>;
struct Shape {
    Lengths edge;
    int area, group;
};
Polygon path(const Lengths& l) {
    Point v{0, 0};
    Polygon p;
    for (int i = 0; i < 6; ++i)
        if (l[i]) {
            p.push_back(v);
            v = v + DIR[i].times(l[i]);
        }
    ensure(v == Point{0, 0}, "walk does not close");
    return p;
}
int area(const Polygon& p) {
    int a = 0;
    for (size_t i = 1; i < p.size(); ++i)
        a += det(p[i - 1], p[i]);
    return a;
}
// A canonical unordered set of actual polygon corners (omit zero edges).
Polygon canonical(Polygon p) {
    Polygon best;
    for (int k = 0; k < 6; ++k) {
        for (int j = 0; j < 2; ++j) {
            for (auto& v : p)
                swap(v.x, v.y);
            Polygon q = p;
            sort(q.begin(), q.end());
            Point t = q[0];
            for (auto& v : q)
                v = v - t;
            if (best.empty() || q < best)
                best = q;
        }
        for (auto& v : p)
            v = v.rot();
    }
    return best;
}
struct Box {
    int x0 = 0, x1 = 0, y0 = 0, y1 = 0, s0 = 0, s1 = 0;
    explicit Box(const Polygon& p) {
        for (Point v : p) {
            x0 = min(x0, v.x);
            x1 = max(x1, v.x);
            y0 = min(y0, v.y);
            y1 = max(y1, v.y);
            s0 = min(s0, v.x + v.y);
            s1 = max(s1, v.x + v.y);
        }
    }
    int translations(int n) const {
        int total = 0;
        for (int x = -n - x0; x <= n - x1; ++x)
            total += max(0, min(n - y1, n - s1 - x) - max(-n - y0, -n - s0 - x) + 1);
        return total;
    }
};
struct Library {
    int n, total, groups = 0, placements = 0;
    vector<int> mult;
    vector<Shape> walks;
    explicit Library(int side) : n(side), total(6 * n * n), mult(total + 1) {
        map<Polygon, int> names;
        for (int a = 1; a <= 2 * n; ++a)
            for (int b = 0; b <= 2 * n - a; ++b)
                for (int c = 0; c <= 2 * n - b; ++c)
                    for (int d = 0; d <= 2 * n - c; ++d) {
                        int e = a + b - d, f = c + d - a;
                        if (e < 0 || f < 0 || d + e > 2 * n || e + f > 2 * n || f + a > 2 * n)
                            continue;
                        Lengths l{a, b, c, d, e, f};
                        bool proper = true;
                        for (int i = 1; i < 5; ++i)
                            if (!l[i] && !l[i + 1])
                                proper = false;
                        if (!proper)
                            continue;
                        Polygon p = path(l);
                        int A = area(p);
                        if (A <= 0 || A >= total)
                            continue;
                        int ways = Box(p).translations(n);
                        if (!ways)
                            continue;
                        auto [it, first] = names.emplace(canonical(p), groups);
                        if (first) {
                            ++groups;
                            ++mult[A];
                        }
                        walks.push_back({l, A, it->second});
                        // Count all placed polygons once, labeled by the first nonzero
                        // direction in the fixed global order (0 if a horizontal edge).
                        // If direction 0 is missing, direction 1 must be present.
                        placements += ways * (1 + int(f == 0));
                    }
    }
    vector<int> windows(int width) const {
        vector<int> ok;
        for (int a = 1; a <= total / 2; ++a) {
            bitset<CELLS + 1> reach;
            reach.set(0);
            for (int b = a; b <= min(total - 1, a + width); ++b)
                for (int k = 0; k < mult[b]; ++k)
                    reach |= reach << b;
            if (reach[total])
                ok.push_back(a);
        }
        return ok;
    }
};
// Three rotated descriptions of each face. Store three times the centroid.
struct Pixel {
    int y, bit;
};
Pixel cell(Point z) {
    int x0 = third(z.x), y0 = third(z.y);
    assert(z.x - 3 * x0 == z.y - 3 * y0);
    return {y0, 2 * x0 + z.x - 3 * x0 - 1};
}
vector<Point> raster(const Polygon& p) {
    Box box(p);
    vector<Point> faces;
    for (int y = box.y0; y < box.y1; ++y)
        for (int x = box.x0; x < box.x1; ++x)
            for (int e : {1, 2}) {
                Point z{3 * x + e, 3 * y + e};
                bool inside = true;
                for (size_t k = 0; k < p.size(); ++k) {
                    Point u = p[k], v = p[(k + 1) % p.size()];
                    if (det(v - u, z - u.times(3)) <= 0) {
                        inside = false;
                        break;
                    }
                }
                if (inside)
                    faces.push_back(z);
            }
    ensure(int(faces.size()) == area(p), "face enumeration does not match shoelace");
    return faces;
}
struct Grid {
    U rows[3][R + 2]{};
    bool empty() const {
        for (auto& a : rows)
            for (U x : a)
                if (x)
                    return false;
        return true;
    }
    explicit Grid(int n) {
        for (Point p : raster(path({n, n, n, n, n, n}))) {
            p = p + Point{0, -3 * n};
            for (int k = 0; k < 3; ++k) {
                Pixel q = cell(p);
                ensure(q.y >= -n && q.y < n && q.bit >= -2 * n && q.bit < 2 * n, "invalid board");
                rows[k][q.y + n + 1] |= U(1) << (q.bit + 2 * n);
                p = p.inverse();
            }
        }
    }
};
struct Ray {
    int row, bit;
    // a ray pointing in the negative direction reads the bits in reverse
    inline int length(const U* line, bool reverse) const {
        if (!row)
            return 0;
        return reverse ? countl_one(line[row] << (63 - bit)) : countr_one(line[row] >> bit);
    }
};
struct Anchor {
    Point v;
    bool outsideCorner = false;
    int baseRow[3], baseBit[3];
    Ray ray[6][2][R]{};
    void init(Point start, int n) {
        v = start;
        Point u = v;
        for (int k = 0; k < 3; ++k) {
            baseRow[k] = u.y + n + 1;
            baseBit[k] = 2 * (u.x + n);
            u = u.inverse();
        }
        for (int j = 0; j < 6; ++j) {
            if (v == DIR[j].times(n))
                outsideCorner = true;
            for (int s = 0; s < 2; ++s)
                for (int h = 0; h < 2 * n; ++h) {
                    int d = (j + 2 * s) % 6;
                    Point z = (v + DIR[j + 1].times(h)).times(3) + DIR[d] + DIR[j + 1];
                    for (int k = 0; k < d % 3; ++k)
                        z = z.inverse();
                    Pixel u = cell(z);
                    if (u.y >= -n && u.y < n && u.bit >= -2 * n && u.bit < 2 * n)
                        ray[j][s][h] = {u.y + n + 1, u.bit + 2 * n};
                }
        }
    }
};
struct Stripe {
    int row, left;
    U bits;
};
struct Template {
    int type, delta;
    Lengths l;
    vector<Stripe> stripe[6];
    int span[2][R]{};
    Template(const Shape& s, int cls, int a) : type(cls), delta(s.area - a), l(s.edge) {
        vector<Point> f = raster(path(l));
        // Split 120 degrees into two 60-degree wedges sharing the ray d_1.
        U raw[2][R]{};
        for (Point t : f) {
            int side = t.x < 0;
            if (side)
                t = {-t.x, t.x + t.y};
            auto [row, b] = cell(t);
            ensure(row >= 0 && row < R && b >= 0 && b < 2 * R, "invalid wedge coordinates");
            raw[side][row] |= U(1) << b;
        }
        for (int j = 0; j < 2; ++j)
            for (int r = 0; r < R; ++r) {
                int len = popcount(raw[j][r]);
                ensure(raw[j][r] == (U(1) << len) - 1, "noninitial wedge row");
                ensure(!r || span[j][r - 1] >= len, "nonmonotone wedge");
                span[j][r] = len;
            }
        for (int i = 0; i < 6; ++i) {
            map<int, vector<int>> rows;
            for (auto& t : f) {
                auto [r, b] = cell(t);
                rows[r].push_back(b);
                t = t.rot();
            }
            for (auto& [r, w] : rows) {
                sort(w.begin(), w.end());
                ensure(w.back() - w.front() + 1 == int(w.size()), "disconnected stripe");
                stripe[i].push_back({r, w.front(), (U(1) << w.size()) - 1});
            }
        }
    }
    void toggle(Grid& g, const Anchor& z, int dir, bool adding) const {
        for (int k = 0; k < 3; ++k) {
            U* p = g.rows[k] + z.baseRow[k];
            int b = z.baseBit[k];
            for (auto t : stripe[(dir + 6 - k) % 6]) {
                assert(b + t.left >= 0 && b + t.left < 64);
                U m = t.bits << (b + t.left);
                assert((p[t.row] & m) == (adding ? m : 0));
                p[t.row] ^= m;
            }
        }
        (void)adding;
    }
};

// Construct the downward closure of all terminal multiplicity vectors.
// Incoming arcs are added in reverse mixed-radix order.
struct Sums {
    int cap[MAX_D + 1]{}, stride[MAX_D + 1]{};
    vector<unsigned char> arcs;
    Sums(const Library& lib, int a, int d) {
        size_t len = 1;
        for (int r = 0; r <= d; ++r) {
            stride[r] = int(len);
            cap[r] = a + r < lib.total ? min(lib.mult[a + r], lib.total / (a + r)) : 0;
            len *= cap[r] + 1;
            ensure(len <= 30000000, "area array size limit");
        }
        arcs.assign(len, 0);
        for (int i = int(len) - 1; i >= 0; --i) {
            int counts[MAX_D + 1]{};
            int area = 0;
            for (int j = 0; j <= d; ++j) {
                counts[j] = (i / stride[j]) % (1 + cap[j]);
                area += counts[j] * (a + j);
            }
            if (counts[0] && area == lib.total)
                arcs[i] = M;
            if (arcs[i])
                for (int j = 0; j <= d; ++j)
                    if (counts[j])
                        arcs[i - stride[j]] |= 1 << j;
        }
    }
};
struct Menu {
    U w[B]{};
    void set(int i) { w[i >> 6] |= U(1) << (i & 63); }
};
struct Wedge {
    int orientation = 0;
    bool one = false;
};
struct Options {
    bool raw = false, enumerate = false;
    int part = 0, parts = 1, split = 0;
    U limit = 0;
};
struct Pivot {
    int index, dir;
};
struct Checker {
    const Library& lib;
    Options opt;
    int a, d, n;
    Sums sums;
    Grid board;
    vector<Template> items;
    int blocks = 0, small = 0, height = 0;
    Menu colors[M]{}, pointed{}, initial{}, ranks{};
    Menu allowed[2][R][2 * R + 1]{};
    vector<Menu> group;
    Anchor loc[P * P];
    Wedge runs[64][3]{};
    int number[64]{};
    U nodes = 0;
    int found = 0;
    uint64_t shardIndex = 0, prefix = 0;
    struct Chosen {
        int id, index, dir;
    };
    vector<Chosen> chosen;
    U covers = 0;
    bool limit = false;
    explicit Checker(const Library& lib, int a, int d, Options o)
        : lib(lib), opt(o), a(a), d(d), n(lib.n), sums(lib, a, d), board(n) {
        if (!sums.arcs[0])
            return;
        chosen.resize(lib.total / a);
        // From bottom to top: indices 0..2 of a top triple are the
        // sectors 2,1,0. Indices 3..5 below are sectors 3,4,5.
        for (int t = 0; t < 64; ++t) {
            auto has = [t](int j) {
                j = (j + 6) % 6;
                return (t >> (j < 3 ? 2 - j : j)) & 1;
            };
            for (int j = 0; j < 6; ++j)
                if (has(j) && !has(j - 1) && !(has(j + 1) && has(j + 2))) {
                    runs[t][number[t]++] = {j, !has(j + 1)};
                }
        }
        for (int j = -n; j <= n; ++j)
            for (int i = -n; i <= n; ++i)
                if (abs(i + j) <= n)
                    loc[(j + n) * P + i + n].init({i, j}, n);
        map<int, int> dict;
        for (int angle = 1; angle <= 2; ++angle)
            for (auto& s : lib.walks) {
                int r = s.area - a;
                if (r < 0 || r > d || !(sums.arcs[0] >> r & 1) || angle != 1 + (s.edge[5] > 0))
                    continue;
                int i = int(items.size());
                ensure(i < MAX_BITS, "too many walks in one window");
                auto [it, fresh] = dict.emplace(s.group, int(dict.size()));
                int g = it->second;
                if (fresh)
                    group.emplace_back();
                group[g].set(i);
                items.emplace_back(s, g, a);
                if (angle == 1) {
                    pointed.set(i);
                    small = i / 64 + 1;
                }
                for (int m = 0; m < 1 << (d + 1); ++m)
                    if (m >> r & 1)
                        colors[m].set(i);
                for (int side = 0; side < 2; ++side)
                    for (int k = 0; k < 2 * n; ++k) {
                        int m = items.back().span[side][k];
                        if (m)
                            height = max(height, k + 1);
                        for (int len = m; len <= 4 * n; ++len)
                            allowed[side][k][len].set(i);
                    }
            }
        blocks = int(items.size() + 63) / 64;
    }
    int filter(const Anchor& v, int j, bool sharp, const Menu& supply, Menu& out) const {
        int nw = sharp ? small : blocks;
        if (!nw)
            return 0;
        U nonempty = 0;
        for (int k = 0; k < nw; ++k)
            nonempty |= (out.w[k] = supply.w[k] & (sharp ? pointed.w[k] : ~U(0)) &
                                    (v.outsideCorner ? ~ranks.w[k] : ~U(0)));
        if (!nonempty)
            return 0;
        // In each wedge every face row is an initial interval. Constraints
        // after a shorter or equal free prefix are redundant by monotonicity.
        for (int side = 0; side < (sharp ? 1 : 2); ++side) {
            int direction = (j + 2 * side) % 6;
            const auto* tests = v.ray[j][side];
            const U* row = board.rows[direction % 3];
            int shortest = 4 * n;
            for (int h = 0; h < height; ++h) {
                int run = tests[h].length(row, direction >= 3);
                if (run >= shortest)
                    continue;
                shortest = run;
                const auto& mask = allowed[side][h][run];
                U any = 0;
                for (int k = 0; k < nw; ++k)
                    any |= (out.w[k] &= mask.w[k]);
                if (!any)
                    return 0;
                if (!run)
                    break;
            }
        }
        int size = 0;
        for (int k = 0; k < nw; ++k)
            size += popcount(out.w[k]);
        return size;
    }
    bool choose(int level, const Menu& supply, Pivot& where, Menu& options) const {
        if (level == 0) {
            where = {n, 0};
            return filter(loc[n], 0, false, supply, options) > 0;
        }
        int best = MAX_BITS + 1, first = 0;
        // Process sharp sectors first for early failure. Resolve ties by
        // the original scan order, even across the two passes.
        auto test = [&](int v, int j, bool one) {
            int order = v * 6 + j;
            Menu tmp;
            int count = filter(loc[v], j, one, supply, tmp);
            if (!count)
                return false;
            if (!one && small) {
                int acute = 0;
                for (int k = 0; k < small; ++k)
                    acute += popcount(tmp.w[k] & pointed.w[k]);
                if (acute && count - acute <= best) {
                    Menu partner;
                    if (!filter(loc[v], (j + 1) % 6, true, supply, partner)) {
                        count -= acute;
                        if (!count)
                            return false;
                        for (int k = 0; k < small; ++k)
                            tmp.w[k] &= ~pointed.w[k];
                    }
                }
            }
            if (count < best || (count == best && order < first)) {
                first = order;
                best = count;
                where = {v, j};
                copy_n(tmp.w, blocks, options.w);
            }
            return true;
        };
        Pivot pending[3 * P * P];
        int np = 0;
        for (int y = 0; y <= 2 * n; ++y) {
            U top = board.rows[0][y + 1], bot = board.rows[0][y];
            U s0 = top, s1 = top << 1, s2 = top << 2, s3 = bot << 1, s4 = bot, s5 = bot >> 1;
            U z = ((s0 & ~s5 & ~(s1 & s2)) | (s1 & ~s0 & ~(s2 & s3)) | (s2 & ~s1 & ~(s3 & s4)) |
                   (s3 & ~s2 & ~(s4 & s5)) | (s4 & ~s3 & ~(s5 & s0)) | (s5 & ~s4 & ~(s0 & s1))) &
                  EVEN;
            while (z) {
                int bit = countr_zero(z);
                z &= z - 1;
                int code = ((s2 >> bit) & 7) | (((s3 >> bit) & 7) << 3);
                int v = y * P + bit / 2;
                assert(number[code] > 0);
                for (int t = 0; t < number[code]; ++t) {
                    auto [j, one] = runs[code][t];
                    if (one) {
                        if (!test(v, j, true))
                            return false;
                    } else
                        pending[np++] = {v, j};
                }
            }
        }
        for (int i = 0; i < np; ++i) {
            const auto [v, j] = pending[i];
            if (!test(v, j, false))
                return false;
        }
        ensure(best <= MAX_BITS, "nonempty board lacks a corner");
        return true;
    }
    bool visit(int level, int state, const Menu& taken) {
        if (opt.limit && nodes == opt.limit)
            return limit = true;
        ++nodes;
        if (level <= opt.split)
            ++prefix;
        if (sums.arcs[state] == M) {
            ensure(board.empty(), "premature termination");
            ++covers;
            if (opt.enumerate) {
                emit(level, "cover");
                return false;
            }
            found = level;
            return true;
        }
        Menu supply, options;
        for (int k = 0; k < blocks; ++k)
            supply.w[k] = colors[sums.arcs[state]].w[k] & ~taken.w[k];
        Pivot p{};
        if (!choose(level, supply, p, options))
            return false;
        for (int k = 0; k < blocks; ++k) {
            U choices = options.w[k];
            while (choices) {
                int id = 64 * k + countr_zero(choices);
                choices &= choices - 1;
                const auto& t = items[id];
                // Candidate indices at the split depth are identical in
                // every shard, because the prefix is replayed in full.
                if (level == opt.split && int(shardIndex++ % opt.parts) != opt.part)
                    continue;
                if (!level) {
                    if (!opt.raw) {
                        if (t.l[5] && t.l[0] < t.l[5])
                            continue;
                        ranks = Menu{};
                        for (int i = 0; i < t.type; ++i)
                            for (int j = 0; j < blocks; ++j)
                                ranks.w[j] |= group[i].w[j];
                    }
                }
                Menu unavailable;
                for (int w = 0; w < blocks; ++w)
                    unavailable.w[w] = taken.w[w] | group[t.type].w[w];
                if (opt.enumerate)
                    chosen[level] = {id, p.index, p.dir};
                t.toggle(board, loc[p.index], p.dir, true);
                bool stop = visit(level + 1, state + sums.stride[t.delta], unavailable);
                t.toggle(board, loc[p.index], p.dir, false);
                if (stop)
                    return true;
            }
        }
        return false;
    }
    void emit(int length, const char* status) const {
        cout << "{\"n\":" << n << ",\"d\":" << d << ",\"a\":" << a << ",\"part\":" << opt.part
             << ",\"parts\":" << opt.parts << ",\"templates\":" << items.size()
             << ",\"nodes\":" << nodes << ",\"status\":\"" << status << "\"";
        if (opt.split)
            cout << ",\"split\":" << opt.split << ",\"prefix\":" << prefix;
        if (opt.enumerate)
            cout << ",\"covers\":" << covers;
        if (length && opt.enumerate) {
            cout << ",\"supports\":[";
            for (int i = 0; i < length; ++i) {
                auto [id, v, j] = chosen[i];
                int support[6] = {-n, -n, -n, -n, -n, -n};
                for (Point w : path(items[id].l)) {
                    for (int k = 0; k < j; ++k)
                        w = w.rot();
                    w = w + loc[v].v;
                    for (auto& value : support) {
                        value = max(value, w.x);
                        w = w.inverse();
                    }
                }
                cout << (i ? ",[" : "[");
                for (int k = 0; k < 6; ++k)
                    cout << (k ? "," : "") << support[k];
                cout << "]";
            }
            cout << "]";
        }
        cout << "}" << endl;
    }
    void run() {
        if (sums.arcs[0])
            visit(0, 0, initial);
        emit(0, limit ? "limit" : covers ? "sat" : "unsat");
    }
};
int main(int argc, char** argv) {
    ensure(argc >= 3,
           "rows N D [--list] [--a A] [--part I K] [--split L] [--raw] [--enumerate] [--limit L]");
    int n = stoi(argv[1]), d = stoi(argv[2]), a0 = 0;
    ensure(1 <= n && n <= SIDE && 0 <= d && d <= MAX_D, "parameter out of range");
    Options o;
    bool list = false;
    for (int i = 3; i < argc; ++i) {
        string name = argv[i];
        if (name == "--a" && i + 1 < argc)
            a0 = stoi(argv[++i]);
        else if (name == "--split" && i + 1 < argc)
            o.split = stoi(argv[++i]);
        else if (name == "--part" && i + 2 < argc) {
            o.part = stoi(argv[++i]);
            o.parts = stoi(argv[++i]);
        } else if (name == "--list")
            list = true;
        else if (name == "--raw")
            o.raw = true;
        else if (name == "--enumerate")
            o.enumerate = true;
        else if (name == "--limit" && i + 1 < argc)
            o.limit = stoull(argv[++i]);
        else
            throw invalid_argument(name);
    }
    ensure(o.split >= 0 && o.split <= 3 && o.part >= 0 && o.part < o.parts && a0 >= 0 &&
               a0 <= 3 * n * n,
           "invalid arguments");
    ensure(!o.enumerate || a0 > 0, "--enumerate needs --a");
    Library library(n);
    vector<int> live = library.windows(d);
    if (list) {
        cout << "{\"n\":" << n << ",\"d\":" << d << ",\"classes\":" << library.groups
             << ",\"placements\":" << library.placements << ",\"windows\":[";
        for (size_t i = 0; i < live.size(); ++i)
            cout << (i ? "," : "") << live[i];
        cout << "],\"histogram\":[";
        for (int k = 0; k <= library.total; ++k)
            cout << (k ? "," : "") << library.mult[k];
        cout << "]}" << endl;
        return 0;
    }
    if (a0)
        ensure(find(live.begin(), live.end(), a0) != live.end(), "infeasible window");
    reverse(live.begin(), live.end());
    for (int a : live)
        if (!a0 || a == a0) {
            auto r = make_unique<Checker>(library, a, d, o);
            r->run();
            if (r->found)
                break;
        }
    return 0;
}
} // namespace rows
int main(int argc, char** argv) try {
    return rows::main(argc, argv);
} catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
}
