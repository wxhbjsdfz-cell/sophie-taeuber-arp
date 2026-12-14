// Exact search for the Sophie Taeuber-Arp number. All geometry is integral.
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

using namespace std;
using Word = uint64_t;
using Six = array<int, 6>;
int mod6(int i) { return (i+6)%6; }
constexpr int SIDE = 24, STRIDE = 2*SIDE+1, V = STRIDE*STRIDE;
constexpr int STEPS = 64, MAXWORDS = 4, NCOL = 6;
constexpr int dx[] = {1,0,-1,-1,0,1};
constexpr int dy[] = {0,1,1,0,-1,-1};
constexpr int at(int x, int y) { return x+SIDE + (y+SIDE)*STRIDE; }
void require(bool c, const string &s) { if (!c) throw runtime_error(s); }

Six canonical(const Six &l) {
    Six best = l;
    for (int k = 0; k < 6; ++k) for (int sign: {-1,1}) {
        Six a;
        for (int t=0; t<6; ++t) a[t] = l[mod6(k+sign*t)];
        best = min(a,best);
    }
    return best;
}
struct Shape {
    Six edge, high;
    int area, cls;
};
struct Catalog {
    int n, N, classes=0;
    vector<int> counts;
    vector<Shape> list;
    explicit Catalog(int side): n(side), N(6*n*n), counts(N+1,0) {
        map<Six,int> ids;
        for(int w=1; w<=2*n; ++w) for(int h=1; h<=2*n; ++h)
        for(int p=0; p<=min(w-1,h); ++p) for(int q=0; q<=min(w,h); ++q) {
            if(w+h-p-q > 2*n || w+h-min(p,q) > 3*n) continue;
            int area = 2*w*h-p*p-q*q;
            if(area<=0 || area>=N) continue;
            Six edge{w-p,h-q,q,w-q,h-p,p};
            auto [it,fresh] = ids.emplace(canonical(edge),classes);
            if(fresh) { ++counts[area]; ++classes; }
            list.push_back({edge,{w-p,w+h-p-q,h,p,0,0},area,it->second});
        }
    }
    // Bounded subset sum, independent of the geometric search.
    bool possible(int a, int d) const {
        if (a < 1 || a > N/2 || (N+a+d-1)/(a+d)>N/a) return false;
        vector<int> left(N+1,-1);
        left[0]=0;
        for(int b=a; b<=min(a+d,N-1); ++b) {
            for(int i=0; i<=N; ++i) {
                if (left[i]>=0) left[i]=counts[b];
                else if (i>=b && left[i-b]>0) left[i]=left[i-b]-1;
            }
        }
        return left[N]>=0;
    }
};

struct Areas {
    int a,d,N;
    int stride[NCOL]{}, cap[NCOL]{}, used[NCOL]{};
    vector<signed char> memo;
    // Bit r signals that one more piece of area a+r can still lead
    // to the target, subject to capacities and at least one minimum.
    int build(int index,int rem) {
        signed char &v=memo[index];
        if(v!=-1) return v;
        if(!rem) return v=(used[0] ? (1<<NCOL) : 0);
        v=0;
        for(int k=0; k<=d && a+k<=rem; ++k) if(used[k]<cap[k]) {
            ++used[k];
            if(build(index+stride[k],rem-a-k)) v |= 1<<k;
            --used[k];
        }
        return v;
    }
    Areas(const Catalog &c,int low,int width):a(low),d(width),N(c.N) {
        size_t m=1;
        for(int k=0; k<=d; ++k) {
            stride[k]=int(m);
            cap[k]=a+k<N ? min(c.counts[a+k],N/(a+k)) : 0;
            m*=cap[k]+1;
            require(m<=50000000,"area table too large");
        }
        memo.assign(m,-1);
        build(0,N);
    }
};

struct Bits {
    Word b[MAXWORDS]{};
    void set(int i) { b[i/64] |= Word(1)<<(i%64); }
};
struct Delta { int offset; unsigned char mask; };
struct Tile {
    int color, cls;
    Six high;
    array<vector<Delta>,6> moves;
};
unsigned char sector(int d,int len) {
    int bits=((1<<len)-1)<<d;
    return (bits & 63) | (bits>>6);
}
struct Corner { int v; unsigned char mask; };
struct Run { int d, len; };
struct Runs {
    Run r[3];
    int count=0;
    bool acute=false;
};
struct Position {
    int f[12];
    int corner;
};
struct Placed {
    int high[12];
    int id;
};
struct Options {
    uint64_t limit=0;
    int part=0, parts=1;
    bool symmetry=true;
};
struct Search {
    const Catalog &c;
    int a,d,n,N;
    Options opt;
    Areas areas;
    vector<Tile> tiles;
    vector<Bits> same;
    Bits acute{}, active[1<<NCOL]{}, forbidden[STEPS+1]{};
    int words=0, sharpWords=0;
    Bits allow[4][2*SIDE+2];
    vector<array<Bits,6>> fit;
    Position pos[V]{};
    unsigned char freeMask[V]{};
    Runs rules[64]{};
    int boardCorners[6]{};
    Placed stack[STEPS]{};
    Corner todo[STEPS+1][V];
    int ntodo[STEPS+1]{};
    int rootClass=-1;
    Bits cornerBan{};


    uint64_t nodes=0;
    uint64_t depth[STEPS+1]{};
    int solution=0, rootIndex=0;
    bool interrupted=false;
    explicit Search(const Catalog &cat,int low,int width,Options options):
        c(cat),a(low),d(width),n(c.n),N(c.N),opt(options),areas(c,a,d),fit(V) {
        if(!areas.memo[0]) return;
        require(N/a<=STEPS,"need more search levels");
        for(int mask=1; mask<63; ++mask) for(int j=0; j<6; ++j) {
            if(!(mask>>j&1) || (mask>>mod6(j-1)&1)) continue;
            int len=1;
            while(mask>>mod6(j+len)&1) ++len;
            if(len<3) {
                auto &rs=rules[mask];
                rs.r[rs.count++]={j,len};
                rs.acute|=len==1;
            }
        }
        makeTiles();
        makeBoard();
    }
    void makeTiles() {
        map<int,int> ids;
        for(int angle=1; angle<=2; ++angle) {
            for(const auto &s:c.list) {
                int r=s.area-a;
                if (r<0 || r>d || !(areas.memo[0]>>r&1)) continue;
                if (angle!=1+(s.edge[5]>0)) continue;
                int i=int(tiles.size());
                require(i<64*MAXWORDS,"need more template bits");
                int cls=ids.emplace(s.cls,int(ids.size())).first->second;
                if(cls==int(same.size())) same.emplace_back();
                same[cls].set(i);
                if(angle==1) acute.set(i);
                for(int j=0; j<4; ++j)
                    for(int k=s.high[j]; k<=2*n; ++k) allow[j][k+1].set(i);
                for(int x=0; x<(1<<(d+1)); ++x) if(x>>r&1) active[x].set(i);
                Tile t{r,cls,s.high,{}};
                for(int j=0; j<6; ++j) {
                    int offset=0;
                    for(int l=0; l<6; ++l) if(s.edge[l]) {
                        int prev=mod6(l-1);
                        while(!s.edge[prev]) prev=mod6(prev-1);
                        int dir=mod6(l+j);
                        int len=mod6(prev+3-l);
                        require(len==1 || len==2, "bad interior angle");
                        for(int k=0; k<s.edge[l]; ++k) {
                            t.moves[j].push_back({offset,sector(dir,k?3:len)});
                            offset+=dx[dir]+STRIDE*dy[dir];
                        }
                    }
                    require(!offset,"bad perimeter");
                }
                tiles.push_back(std::move(t));
            }
            if(angle==1) sharpWords=int((tiles.size()+63)/64);
        }
        words=int((tiles.size()+63)/64);
    }
    void makeBoard() {
        auto inside=[this](int x,int y) {
            return abs(x)<=n && abs(y)<=n && abs(x+y)<=n;
        };
        for(int y=-n; y<=n; ++y) for(int x=-n; x<=n; ++x) {
            if(!inside(x,y)) continue;
            int v=at(x,y);
            auto &p=pos[v];
            int f[]={x,x+y,y,-x,-x-y,-y};
            for(int i=0;i<12;++i) p.f[i]=f[i%6];
            for(int j=0;j<6;++j) {
                int k=mod6(j+1);
                if(inside(x+dx[j],y+dy[j]) && inside(x+dx[k],y+dy[k]))
                    freeMask[v] |= 1<<j;
                for(int w=0;w<words;++w) {
                    Word m=~Word(0);
                    for(int i=0;i<4;++i) m &= allow[i][1+n-p.f[i+j]].b[w];
                    fit[v][j].b[w]=m;
                }
            }
            if(rules[freeMask[v]].count) {
                p.corner=1;
                require(ntodo[0]<6,"too many board corners");
                boardCorners[ntodo[0]]=v;
                todo[0][ntodo[0]++]={v,freeMask[v]};
            }
        }
        require(ntodo[0]==6 && freeMask[at(0,-n)]==3,"incorrect board");
    }
    inline const Word *below(int i,int t) const {
        return allow[i][max(0,t+1)].b; // differences are at most 2n
    }
    // Test separation from each earlier piece by one of six normals.
    int candidates(int level,int state,int v,int j,bool sharp,Bits &out,int cut) const {
        int count=0;
        int nw=sharp ? sharpWords : words;
        if(!nw) return 0;
        const auto &p=pos[v];
        const int *f=p.f+j;
        const Word *room=fit[v][j].b, *valid=active[areas.memo[state]].b;
        const Word *taken=forbidden[level].b;
        for(int w=0; w<nw; ++w) {
            Word m=room[w] & valid[w] & ~taken[w]; if(p.corner) m &= ~cornerBan.b[w];
            if(sharp) m &= acute.b[w];
            out.b[w]=m;
        }
        for(int k=level-1;k>=0;--k) {
            const int *h=stack[k].high+j;
            if(h[1]+f[4]<=0 || h[2]+f[5]<=0) continue;
            int b3=-h[0]-f[3];
            if(sharp && b3>=0) continue;
            const Word *a0=below(0,-h[3]-f[0]), *a1=below(1,-h[4]-f[1]);
            const Word *a2=below(2,-h[5]-f[2]), *a3=below(3,b3);
            Word any=0;
            for(int w=0;w<nw;++w)
                any |= (out.b[w] &= a0[w]|a1[w]|a2[w]|a3[w]);
            if(!any) return 0;
        }
        for(int w=0;w<nw;++w) {
            count+=popcount(out.b[w]);
            if(count>=cut) break;
        }
        return count;
    }
    static constexpr int A=1;
    static constexpr int W=4;
    struct Tip {
        Corner z;
        int j;
        Word mask[W];
        Word opposite;
    };
    static constexpr int MAXTIPS=512;
    struct Buffer { Tip sharp[MAXTIPS], obtuse[MAXTIPS]; int n1,n2; };
    Buffer buf[STEPS+1]{};
    template<bool one>
    inline bool cut(Word *bits,const int *f,int j,int k) const {
        const int *h=stack[k].high+j;
        if(h[1]+f[4]<=0 || h[2]+f[5]<=0) return true;
        int b3=-h[0]-f[3];
        if(one && b3>=0) return true;
        const Word *a0=below(0,-h[3]-f[0]), *a1=below(1,-h[4]-f[1]);
        const Word *a2=below(2,-h[5]-f[2]), *a3=below(3,b3);
        Word x=0;
        for(int w=0;w<(one?A:W);++w) x|=(bits[w]&=a0[w]|a1[w]|a2[w]|a3[w]);
        return x!=0;
    }
    template<bool one>
    inline bool fresh(int level,int v,int j,Word *dst,Word const *supply) const {
        const auto &p=pos[v];
        const Word *room=fit[v][j].b;
        Word any=0;
        for(int w=0;w<(one?A:W);++w) {
            Word m=room[w]&supply[w];
            if(p.corner) m&=~cornerBan.b[w];
            if(one) m&=acute.b[w];
            any|=dst[w]=m;
        }
        if(!any) return false;
        for(int k=level-1;k>=0;--k) if(!cut<one>(dst,p.f+j,j,k)) return false;
        return true;
    }
    bool choose(int level,int state,int &v,int &j,Bits &out,int &nw,bool &flipped) {
        if(level==0) {
            require(words<=W && sharpWords<=A,"test template size");
            v=at(0,-n);j=0;nw=words;
            return candidates(0,0,v,j,false,out,100000)>0;
        }
        Buffer &cur=buf[level], &prv=buf[level-1];
        int best=100000;
        const Tip *winner=nullptr;
        Word supply[W];
        for(int w=0;w<W;++w) supply[w]=active[areas.memo[state]].b[w]&~forbidden[level].b[w];
        cur.n1=cur.n2=0;
        auto score=[&](const Tip &p,bool sharp) {
            int n=popcount(p.mask[0]);
            if(sharp) {
                if(!n) return false;
                if(n<best) {best=n; winner=&p; nw=1;flipped=false;}
                return true;
            }
            for(int w=1;w<W;++w) n+=popcount(p.mask[w]);
            int hot=popcount(p.mask[0]&acute.b[0]);
            int other=popcount(p.opposite);
            bool swap=other<hot;
            n-=swap ? hot-other:0;
            if(!n) return false;
            if(n<best) {best=n;winner=&p;nw=words;flipped=swap;}
            return true;
        };
        for(int angle=1;angle<=2;++angle) {
            for(int i=0;i<ntodo[level];++i) {
                auto z=todo[level][i];
                const Runs &rs=rules[z.mask];
                for(int k=0;k<rs.count;++k) if(rs.r[k].len==angle) {
                    int dir=rs.r[k].d;
                    if(cur.n1>=MAXTIPS || cur.n2>=MAXTIPS) throw logic_error("tip overflow");
                    Tip &p=angle==1?cur.sharp[cur.n1++]:cur.obtuse[cur.n2++];
                    p.z=z;p.j=dir;
                    if(angle==1) {
                        if(!fresh<true>(level,z.v,dir,p.mask,supply)) return false;
                    } else {
                        if(!fresh<false>(level,z.v,dir,p.mask,supply)) return false;
                        p.opposite=0;
                        if(p.mask[0]&acute.b[0])
                            fresh<true>(level,z.v,mod6(dir+1),&p.opposite,supply);
                    }
                    if(!score(p,angle==1)) return false;
                }
            }
            if(level<=1) continue;
            for(int i=0;i<(angle==1?prv.n1:prv.n2);++i) {
                const Tip &q=angle==1?prv.sharp[i]:prv.obtuse[i];
                if(freeMask[q.z.v]!=q.z.mask) continue;
                if(cur.n1>=MAXTIPS || cur.n2>=MAXTIPS) throw logic_error("tip overflow");
                Tip &p=angle==1?cur.sharp[cur.n1++]:cur.obtuse[cur.n2++];
                p.z=q.z;p.j=q.j;
                const int *f=pos[p.z.v].f;
                if(angle==1) {
                    p.mask[0]=q.mask[0]&supply[0];
                    if(!p.mask[0] || !cut<true>(p.mask,f+p.j,p.j,level-1)) return false;
                } else {
                    for(int w=0;w<W;++w) p.mask[w]=q.mask[w]&supply[w];
                    if(!cut<false>(p.mask,f+p.j,p.j,level-1)) return false;
                    p.opposite=q.opposite&supply[0];
                    if(p.opposite && (p.mask[0]&acute.b[0])) {
                        int d=mod6(p.j+1);
                        cut<true>(&p.opposite,f+d,d,level-1);
                    }
                }
                if(!score(p,angle==1)) return false;
            }
        }
        if(!winner) throw logic_error("nonempty region lacks a corner");
        v=winner->z.v; j=winner->j;
        copy_n(winner->mask,nw,out.b);
        if(flipped) out.b[0]=(out.b[0]&~acute.b[0])|winner->opposite;
        return true;
    }
    bool touchesCorner(const Placed &u) const {
        for(int v:boardCorners) {
            int i=0;
            while(i<6 && pos[v].f[i]<=u.high[i]) ++i;
            if(i==6) return true;
        }
        return false;
    }
    bool place(int level,int state,int v,int j,int id) {
        const Tile &t=tiles[id];
        Placed &u=stack[level];
        u.id=id;
        for(int i=0;i<6;++i) {
            int k=mod6(i+j);
            u.high[k+6]=u.high[k]=pos[v].f[k]+t.high[i];
        }
        if(!level) {
            rootClass=t.cls;
            if(opt.symmetry) {
                if(t.high[3]>0 && t.high[0]>t.high[3]) return false;
                for(int w=0;w<words;++w) cornerBan.b[w]=0;
                for(int i=0;i<rootClass;++i)
                    for(int w=0;w<words;++w) cornerBan.b[w]|=same[i].b[w];
            }
        }
        if(opt.symmetry && t.cls<rootClass && touchesCorner(u)) return false;
        auto &count=ntodo[level+1];
        auto *next=todo[level+1];
        count=0;
        for(auto delta:t.moves[j]) {
            int vertex=v+delta.offset;
            auto &m=freeMask[vertex];
            assert((m&delta.mask)==delta.mask);
            m ^= delta.mask;
            if(rules[m].count) next[count++]={vertex,m};
        }
        if(!level) for(int i=0;i<ntodo[level];++i) {
            auto z=todo[level][i];
            if(freeMask[z.v]==z.mask) next[count++]=z;
        }
        for(int w=0;w<words;++w)
            forbidden[level+1].b[w]=forbidden[level].b[w]|same[t.cls].b[w];
        bool stop=visit(level+1,state+areas.stride[t.color]);
        for(auto delta:t.moves[j]) freeMask[v+delta.offset] ^= delta.mask;
        return stop;
    }
    bool visit(int level,int state) {
        if(opt.limit && nodes==opt.limit) return interrupted=true;
        ++nodes; ++depth[level];
        if(areas.memo[state]==(1<<NCOL)) { solution=level; return true; }
        int v=0,j=0,nw=0;
        Bits available;
        bool flipped=false; if(!choose(level,state,v,j,available,nw,flipped)) return false;
        for(int w=0;w<nw;++w) {
            Word bits=available.b[w];
            while(bits) {
                int id=w*64+countr_zero(bits);
                bits &= bits-1;
                if(level==0 && rootIndex++ % opt.parts!=opt.part) continue;
                if(place(level,state,v,(flipped && !tiles[id].high[3])?mod6(j+1):j,id)) return true;
            }
        }
        return false;
    }
    void run() {
        if(areas.memo[0]) visit(0,0);
        cout<<"{\"n\":"<<n<<",\"d\":"<<d<<",\"a\":"<<a<<",\"part\":"<<opt.part
            <<",\"parts\":"<<opt.parts<<",\"templates\":"<<tiles.size()
            <<",\"nodes\":"<<nodes<<",\"levels\":[";
        for(int i=0;i<=STEPS && depth[i];++i) cout<<(i?",":"")<<depth[i];
        cout<<"],\"status\":\""<<(interrupted?"limit":solution?"sat":"unsat")<<"\"";
        if(solution) {
            cout<<",\"supports\":[";
            for(int i=0;i<solution;++i) {
                cout<<(i?",[":"[");
                for(int j=0;j<6;++j) cout<<(j?",":"")<<stack[i].high[j];
                cout<<"]";
            }
            cout<<"]";
        }
        cout<<"}"<<endl;
    }
};

int main(int argc,char **argv) try {
    require(argc>=3,"usage: search N D [--a A] [--limit NODES] [--part I K] [--list] [--no-symmetry]");
    int n=stoi(argv[1]),d=stoi(argv[2]),low=0;
    require(n>=1 && n<=SIDE && d>=0 && d<NCOL,"out of range");
    Options o;
    bool list=false;
    for(int i=3;i<argc;++i) {
        string s=argv[i];
        if(s=="--list") list=true;
        else if(s=="--a" && i+1<argc) low=stoi(argv[++i]);
        else if(s=="--limit" && i+1<argc) o.limit=stoull(argv[++i]);
        else if(s=="--part" && i+2<argc) {o.part=stoi(argv[++i]);o.parts=stoi(argv[++i]);}
        else if(s=="--no-symmetry") o.symmetry=false;
        else throw invalid_argument("unknown option "+s);
    }
    require(o.part>=0 && o.part<o.parts && low>=0 && low<=3*n*n,"bad parameters");
    Catalog c(n);
    if(list) cout<<"{\"n\":"<<n<<",\"d\":"<<d<<",\"classes\":"<<c.classes<<",\"windows\":[";
    int i=0;
    for(int a=c.N/2; a>=1; --a) if((!low || a==low) && c.possible(a,d)) {
        if(list) cout<<(i++?",":"")<<a;
        else {
            auto s=make_unique<Search>(c,a,d,o);
            s->run();
            if(s->solution) return 0;
        }
    }
    if(list) cout<<"]}"<<endl;
    if(low && !c.possible(low,d)) throw invalid_argument("not an area-feasible window");
    return 0;
} catch(const exception &e) {
    cerr<<e.what()<<'\n'; return 1;
}
