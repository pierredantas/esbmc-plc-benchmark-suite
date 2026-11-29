/* Run the real MatIEC function blocks (TON, TOF, TP, CTU, CTD, SR, RS, R_TRIG, F_TRIG) on fixed input sequences,
   with a scan time of exactly 10 ms, and print the outputs per scan.
   Each block runs in its own function so that no block can disturb another. */
#include "iec_std_lib.h"
#include <stdio.h>
TIME __CURRENT_TIME;
static void tick(void) {
  __CURRENT_TIME.tv_nsec += 10000000;
  if (__CURRENT_TIME.tv_nsec >= 1000000000) { __CURRENT_TIME.tv_nsec -= 1000000000; __CURRENT_TIME.tv_sec += 1; }
}
#define MS(n) __time_to_timespec(1, (n), 0, 0, 0, 0)
#define N 12

static void run_ton(void) {
  int in[N] = {0,1,1,1,1,1,0,1,1,1,1,1};
  TON_data__ a; TON_init__(&a, 0); __CURRENT_TIME = (TIME){0, 0};
  printf("TON PT=30ms: IN Q\n");
  for (int i = 0; i < N; i++) { tick(); __SET_VAR(a., IN, , in[i]); __SET_VAR(a., PT, , MS(30)); TON_body__(&a); printf("%d %d\n", in[i], (int)a.Q.value); }
}
static void run_tof(void) {
  int in[N] = {1,1,0,0,0,0,0,1,0,0,0,0};
  TOF_data__ a; TOF_init__(&a, 0); __CURRENT_TIME = (TIME){0, 0};
  printf("TOF PT=30ms: IN Q\n");
  for (int i = 0; i < N; i++) { tick(); __SET_VAR(a., IN, , in[i]); __SET_VAR(a., PT, , MS(30)); TOF_body__(&a); printf("%d %d\n", in[i], (int)a.Q.value); }
}
static void run_tp(void) {
  int in[N] = {1,0,0,0,0,0,1,0,1,0,0,0};
  TP_data__ a; TP_init__(&a, 0); __CURRENT_TIME = (TIME){0, 0};
  printf("TP PT=30ms: IN Q\n");
  for (int i = 0; i < N; i++) { tick(); __SET_VAR(a., IN, , in[i]); __SET_VAR(a., PT, , MS(30)); TP_body__(&a); printf("%d %d\n", in[i], (int)a.Q.value); }
}
static void run_ctd(void) {
  int cd[10] = {0,0,1,0,1,0,1,0,1,0}, ld[10] = {1,0,0,0,0,0,0,0,0,0};
  CTD_data__ a; CTD_init__(&a, 0);
  printf("CTD PV=3: CD LD Q CV\n");
  for (int i = 0; i < 10; i++) { __SET_VAR(a., CD, , cd[i]); __SET_VAR(a., LD, , ld[i]); __SET_VAR(a., PV, , 3); CTD_body__(&a);
    printf("%d %d %d %d\n", cd[i], ld[i], (int)a.Q.value, (int)a.CV.value); }
}
static void run_ctu(void) {
  int cu[10] = {0,1,0,1,0,1,0,1,0,0}, r[10] = {0,0,0,0,0,0,0,0,1,0};
  CTU_data__ a; CTU_init__(&a, 0);
  printf("CTU PV=3: CU R Q CV\n");
  for (int i = 0; i < 10; i++) { __SET_VAR(a., CU, , cu[i]); __SET_VAR(a., R, , r[i]); __SET_VAR(a., PV, , 3); CTU_body__(&a);
    printf("%d %d %d %d\n", cu[i], r[i], (int)a.Q.value, (int)a.CV.value); }
}
static void run_srrs(void) {
  int s[6] = {1,0,0,1,0,0}, r[6] = {0,0,1,1,0,1};
  SR_data__ f; SR_init__(&f, 0); RS_data__ g; RS_init__(&g, 0);
  printf("SR/RS: S R Q(SR) Q(RS)\n");
  for (int i = 0; i < 6; i++) {
    __SET_VAR(f., S1, , s[i]); __SET_VAR(f., R, , r[i]); SR_body__(&f);
    __SET_VAR(g., S, , s[i]); __SET_VAR(g., R1, , r[i]); RS_body__(&g);
    printf("%d %d %d %d\n", s[i], r[i], (int)f.Q1.value, (int)g.Q1.value); }
}
static void run_edges(void) {
  int clk[6] = {1,1,0,1,0,0};
  R_TRIG_data__ h; R_TRIG_init__(&h, 0); F_TRIG_data__ k; F_TRIG_init__(&k, 0);
  printf("R_TRIG/F_TRIG: CLK Q(R) Q(F)\n");
  for (int i = 0; i < 6; i++) { __SET_VAR(h., CLK, , clk[i]); R_TRIG_body__(&h); __SET_VAR(k., CLK, , clk[i]); F_TRIG_body__(&k);
    printf("%d %d %d\n", clk[i], (int)h.Q.value, (int)k.Q.value); }
}
int main(void) { run_ton(); run_tof(); run_tp(); run_ctd(); run_ctu(); run_srrs(); run_edges(); return 0; }
