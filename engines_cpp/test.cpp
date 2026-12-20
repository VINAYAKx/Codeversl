#include "brain_kernel.h"
#include <cassert>
#include <string>
int main() {
  char r[512];
  double a[3];
  assert(!bk_compute("0.1+1/3", r, sizeof r) && std::string(r) == "13/30");
  assert(bk_compute("7/0", r, sizeof r) < 0);
  assert(bk_compute("4^500000", r, sizeof r) < 0);
  auto p = bk_create();
  assert(bk_version() == 1 && p);
  assert(!bk_add(p, 1, 2, "field theory", "field"));
  assert(!bk_add(p, 2, 1, "force field", "field"));
  bk_hit h[2];
  assert(bk_search(p, "force", h, 2) == 1 && h[0].id == 2);
  int64_t path[3];
  assert(bk_bridge(p, 1, 2, path, 3) == 2);
  assert(!bk_similarity("a b", "b c", a) && a[0] == 1. / 3);
  double x[]{1, 2, 3};
  assert(!bk_stats(x, 3, a) && a[0] == 2);
  assert(!bk_matmul(x, x, 1, 3, 1, a) && a[0] == 14);
  bk_destroy(p);
}
