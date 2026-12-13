_Bool nondet_bool(void);
_Bool A1,B1,A2,B2;
int main(void) {
  while (1) {
    _Bool In = nondet_bool(); A2 = A1; B2 = B1; A1 = In; B1 = In; __ESBMC_assert(A2 == B2, "P");
  }
}
