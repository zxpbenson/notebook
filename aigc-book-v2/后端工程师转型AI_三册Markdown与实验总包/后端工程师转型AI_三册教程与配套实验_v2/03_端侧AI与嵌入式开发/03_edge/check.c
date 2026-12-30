#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include "edge_model.h"
#include "golden.h"
int main(void)
{
    int16_t x[WINDOW_SIZE] = {0};
    struct result r;
    if (predict(x, WINDOW_SIZE, &r) != -2 ||
        predict(x, WINDOW_SIZE-1, &r) != -1 ||
        predict(NULL, WINDOW_SIZE, &r) != -1 ||
        predict(x, WINDOW_SIZE, NULL) != -1) return 1;
    x[5] = INT16_MIN;
    if (predict(x, WINDOW_SIZE, &r) != -2) return 1;
    if (quantize_feature(-4) != -1 || quantize_feature(4) != 1 ||
        quantize_feature(-2000) != -127 || quantize_feature(2000) != 127) return 1;
    for (size_t i = 0; i < WINDOW_SIZE; i++) x[i] = (i % 2) ? 32766 : -32767;
    if (predict(x, WINDOW_SIZE, &r) || r.mad != 32766 || r.diff != 65533) return 1;
    if (check_golden() != 0) return 1;
    while (1) {
        for (size_t i = 0; i < WINDOW_SIZE; i++) {
            long v;
            int ok = scanf("%ld", &v);
            if (i == 0 && ok == EOF && feof(stdin)) return 0;
            if (ok != 1 || v < INT16_MIN || v > INT16_MAX) return 2;
            x[i] = (int16_t)v;
        }
        if (predict(x, WINDOW_SIZE, &r)) return 3;
        printf("%d %d %d %d %" PRId32 " %d\n",r.mad,r.diff,r.q0,r.q1,r.acc,r.hit);
    }
}
