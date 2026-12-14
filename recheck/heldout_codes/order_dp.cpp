// Weighted paths through a multiset of words. The first and last words are fixed.
// The mixed-radix state records multiplicities used in the interior. Keep only the
// preceding and current layers, with an entry only for possible final tokens.
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <vector>

using std::size_t;
using std::vector;

struct Edge {
    double weight, log_lift;
    int equal, qy;
};
struct Sums {
    double z=0, n=0, t=0, q=0, nn=0, tt=0, nt=0;
    void append(const Sums &x, const Edge &edge) {
        const double w=edge.weight;
        z+=w*x.z; n+=w*x.n; t+=w*x.t; q+=w*x.q;
        nn+=w*x.nn; tt+=w*x.tt; nt+=w*x.nt;
        if (edge.equal) {
            const double b=edge.log_lift;
            n+=w*x.z; t+=w*x.z*b;
            if (edge.qy) q+=w*x.z;
            nn+=w*(x.z+2*x.n);
            tt+=w*b*(b*x.z+2*x.t);
            nt+=w*(x.t+b*(x.n+x.z));
        }
    }
};

Sums paths(const vector<int> &counts, const vector<vector<Edge>> &edges) {
    const int k=static_cast<int>(counts.size());
    size_t size=1;
    int length=0;
    vector<size_t> stride(k);
    for (int j=0;j<k;j++) {
        stride[j]=size;
        size*=counts[j]+1;
        length+=counts[j];
    }
    vector<vector<size_t>> layers(length+1);
    vector<size_t> offset(size), capacity(length+1);
    vector<int> active;
    for (size_t s=1;s<size;s++) {
        int depth=0, used=0;
        for (int j=0;j<k;j++) {
            int v=static_cast<int>((s/stride[j])%(counts[j]+1));
            depth+=v;
            used+=(v>0);
        }
        layers[depth].push_back(s);
        offset[s]=capacity[depth];
        capacity[depth]+=used;
    }
    Sums start;
    start.z=1;
    vector<Sums> prev;
    vector<int> mult(k);
    for (int depth=1;depth<=length;depth++) {
        vector<Sums> next(capacity[depth]);
        for (size_t s:layers[depth]) {
            active.clear();
            for (int j=0;j<k;j++) {
                mult[j]=static_cast<int>((s/stride[j])%(counts[j]+1));
                if (mult[j]) active.push_back(j);
            }
            size_t pos=offset[s];
            for (int j:active) {
                Sums &entry=next[pos++];
                if (depth==1) {
                    entry.append(start,edges[k][j]);
                } else {
                    size_t q=offset[s-stride[j]];
                    for (int i:active) {
                        if (i==j && mult[i]==1) continue;
                        entry.append(prev[q++],edges[i][j]);
                    }
                }
            }
        }
        prev.swap(next);
    }
    Sums ans;
    if (!k) ans.append(start,edges[k][k+1]);
    for (int i=0;i<k;i++) ans.append(prev[i],edges[i][k+1]);
    return ans;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::cout << std::setprecision(17);
    int k;
    while (std::cin>>k) {
        vector<int> counts(k);
        for (int &c:counts) std::cin>>c;
        vector<vector<Edge>> edges(k+2,vector<Edge>(k+2));
        for (auto &row:edges) {
            for (auto &e:row) {
                if (!(std::cin>>e.log_lift>>e.equal>>e.qy)) return 1;
                e.weight=std::exp2(e.log_lift);
            }
        }
        const auto v=paths(counts,edges);
        if (!std::isfinite(v.z) || v.z<=0) return 2;
        std::cout << v.z << " " << v.n/v.z << " " << v.t/v.z << " " << v.q/v.z
                  << " " << v.nn/v.z << " " << v.tt/v.z << " " << v.nt/v.z << "\n";
    }
}
