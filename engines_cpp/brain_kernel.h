#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
// Borrow NUL-terminated, pretokenized UTF-8 strings. Return lengths or -1 on
// error.
typedef struct {
  int64_t id;
  double score;
} bk_hit;
int bk_version(void);
void *bk_create(void);
void bk_destroy(void *);
int bk_add(void *, int64_t, int, const char *, const char *);
int bk_search(void *, const char *, bk_hit *, int);
int bk_bridge(void *, int64_t, int64_t, int64_t *, int);
int bk_similarity(const char *, const char *, double *);
int bk_compute(const char *, char *, int);
int bk_stats(const double *, int, double *);
int bk_matmul(const double *, const double *, int, int, int, double *);
#ifdef __cplusplus
}
#endif
