#include "brain_kernel.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <gmpxx.h>
#include <queue>
#include <sstream>
#include <unordered_map>
#include <vector>
using namespace std;
using Counts = unordered_map<string, int>;
using Id = int64_t;
Counts words(string s) {
  Counts f;
  istringstream in(s);
  while (in >> s)
    f[s]++;
  return f;
}
Counts grams(string s) {
  Counts f;
  vector<size_t> pos;
  for (size_t i = 0; i < s.size(); i++)
    if ((s[i] & 192) != 128)
      pos.push_back(i);
  pos.push_back(s.size());
  for (size_t i = 3; i < pos.size(); ++i)
    f[s.substr(pos[i - 3], pos[i] - pos[i - 3])] = 1;
  return f;
}
double norm(const Counts &f) {
  double z = 0;
  for (auto &[_, n] : f)
    z += double(n) * n;
  return sqrt(z);
}
double jac(const Counts &a, const Counts &b) {
  int n = 0;
  for (auto &[k, _] : a)
    n += b.contains(k);
  return n / max(1., double(a.size() + b.size() - n));
}
int bk_similarity(const char *a, const char *b, double *out) try {
  if (!a || !b || !out)
    return -1;
  auto x = words(a), y = words(b);
  double dot = 0;
  for (auto &[w, n] : x)
    if (y.contains(w))
      dot += double(n) * y.at(w);
  out[0] = jac(x, y);
  out[1] = dot / max(1., norm(x) * norm(y));
  out[2] = jac(grams(a), grams(b));
  return 0;
} catch (...) {
  return -1;
}
struct Doc {
  int domain, len;
  double mag;
  Counts tags;
};
struct Graph {
  unordered_map<Id, Doc> docs;
  unordered_map<string, vector<pair<Id, int>>> postings;
  unordered_map<string, vector<Id>> links;
  double total = 0;
};
int bk_version() { return 1; }
void *bk_create() try { return new Graph; } catch (...) {
  return nullptr;
}
void bk_destroy(void *p) { delete static_cast<Graph *>(p); }
int bk_add(void *p, Id id, int d, const char *t, const char *c) try {
  if (!p || !t || !c || id < 1 || d < 0 || d > 12)
    return -1;
  auto &g = *static_cast<Graph *>(p);
  if (g.docs.contains(id))
    return -1;
  auto f = words(t), tags = words(c);
  int n = 0;
  for (auto &[w, count] : f) {
    g.postings[w].emplace_back(id, count);
    n += count;
  }
  for (auto &[w, _] : tags)
    g.links[w].push_back(id);
  g.docs.emplace(id, Doc{d, n, norm(f), tags});
  g.total += n;
  return 0;
} catch (...) {
  return -1;
}
int bk_search(void *p, const char *q, bk_hit *out, int cap) try {
  if (!p || !q || !out || cap < 0)
    return -1;
  auto &g = *static_cast<const Graph *>(p);
  auto f = words(q);
  if (g.docs.empty() || f.empty())
    return 0;
  double avg = max(1., g.total / g.docs.size()), mag = norm(f);
  unordered_map<Id, double> s;
  for (auto &[w, count] : f) {
    auto it = g.postings.find(w);
    if (it == g.postings.end())
      continue;
    auto &rows = it->second;
    double idf =
        log(1 + (g.docs.size() - rows.size() + .5) / (rows.size() + .5));
    for (auto &[i, n] : rows) {
      auto &d = g.docs.at(i);
      s[i] += idf * n * 2.4 / (n + 1.4 * (.25 + .75 * d.len / avg)) +
              .15 * n * count / (d.mag * mag);
    }
  }
  vector<bk_hit> hits;
  hits.reserve(s.size());
  for (auto &[i, v] : s)
    hits.push_back({i, v});
  int n = min(cap, int(hits.size()));
  partial_sort(hits.begin(), hits.begin() + n, hits.end(), [](auto a, auto b) {
    return a.score == b.score ? a.id < b.id : a.score > b.score;
  });
  copy_n(hits.begin(), n, out);
  return n;
} catch (...) {
  return -1;
}
int bk_bridge(void *p, Id a, Id b, Id *out, int cap) try {
  if (!p || !out || cap < 0)
    return -1;
  auto &g = *static_cast<const Graph *>(p);
  int da = g.docs.at(a).domain, db = g.docs.at(b).domain;
  if (da == db || !da || !db)
    return 0;
  using Pair = pair<double, Id>;
  priority_queue<Pair, vector<Pair>, greater<Pair>> q;
  unordered_map<Id, double> dist{{a, 0}};
  unordered_map<Id, Id> prev;
  q.push({0, a});
  while (!q.empty()) {
    auto [c, u] = q.top();
    q.pop();
    if (c > dist[u])
      continue;
    if (u == b) {
      vector<Id> path{b};
      while (path.back() != a)
        path.push_back(prev.at(path.back()));
      if (int(path.size()) > cap)
        return -1;
      reverse_copy(path.begin(), path.end(), out);
      return int(path.size());
    }
    for (auto &[w, _] : g.docs.at(u).tags) {
      auto &near = g.links.at(w);
      double next = c + log1p(near.size());
      for (auto v : near)
        if (!dist.contains(v) || next < dist[v]) {
          dist[v] = next;
          prev[v] = u;
          q.push({next, v});
        }
    }
  }
  return 0;
} catch (...) {
  return -1;
}
struct Parser {
  string s;
  size_t i = 0;
  bool eat(char c) {
    if (i < s.size() && s[i] == c) {
      i++;
      return true;
    }
    return false;
  }
  mpq_class bounded(mpq_class x) {
    if (mpz_sizeinbase(x.get_num_mpz_t(), 2) > 16384 ||
        mpz_sizeinbase(x.get_den_mpz_t(), 2) > 16384)
      throw 1;
    return x;
  }
  mpq_class unary() {
    if (eat('-'))
      return -unary();
    if (eat('+'))
      return unary();
    mpq_class x;
    if (eat('(')) {
      x = expr();
      if (!eat(')'))
        throw 1;
    } else {
      string num;
      int places = 0;
      bool point = false;
      while (i < s.size()) {
        if (s[i] == '.' && !point) {
          point = true;
          i++;
        } else if (isdigit((unsigned char)s[i])) {
          num += s[i++];
          places += point;
        } else
          break;
      }
      if (num.empty())
        throw 1;
      x = mpz_class(num, 10);
      while (places-- > 0)
        x /= 10;
    }
    if (eat('^')) {
      auto e = unary();
      if (e.get_den() != 1 || e > 4096 || e < -4096)
        throw 1;
      int k = e.get_num().get_si();
      if (k < 0) {
        if (x == 0)
          throw 1;
        x = 1 / x;
        k = -k;
      }
      mpq_class a = 1;
      while (k) {
        if (k & 1)
          a = bounded(a * x);
        k /= 2;
        if (k)
          x = bounded(x * x);
      }
      x = a;
    }
    return bounded(x);
  }
  mpq_class term() {
    auto x = unary();
    for (;;) {
      if (eat('*'))
        x *= unary();
      else if (eat('/')) {
        auto v = unary();
        if (!v)
          throw 1;
        x /= v;
      } else
        return x;
      bounded(x);
    }
  }
  mpq_class expr() {
    auto x = term();
    for (;;) {
      if (eat('+'))
        x += term();
      else if (eat('-'))
        x -= term();
      else
        return x;
      bounded(x);
    }
  }
};
int bk_compute(const char *s, char *out, int cap) try {
  if (!s || !out || strlen(s) > 400)
    return -1;
  Parser p{s};
  auto r = p.expr().get_str();
  if (p.i != p.s.size() || int(r.size()) >= cap)
    return -1;
  memcpy(out, r.c_str(), r.size() + 1);
  return 0;
} catch (...) {
  return -1;
}
int bk_stats(const double *x, int n, double *r) {
  if (!x || !r || n < 1)
    return -1;
  double a = 0, v = 0;
  for (int i = 0; i < n; i++) {
    double d = x[i] - a;
    a += d / (i + 1);
    v += d * (x[i] - a);
  }
  if (!isfinite(a) || !isfinite(v))
    return -1;
  r[0] = a;
  r[1] = v / n;
  return 0;
}
int bk_matmul(const double *a, const double *b, int m, int k, int n,
              double *out) {
  if (!a || !b || !out || min({m, k, n}) < 1 || max({m, k, n}) > 4096 ||
      int64_t(m) * k * n > 16000000)
    return -1;
  for (int i = 0; i < m; i++)
    for (int j = 0; j < n; j++) {
      double v = 0;
      for (int h = 0; h < k; h++)
        v += a[i * k + h] * b[h * n + j];
      if (!isfinite(v))
        return -1;
      out[i * n + j] = v;
    }
  return 0;
}
