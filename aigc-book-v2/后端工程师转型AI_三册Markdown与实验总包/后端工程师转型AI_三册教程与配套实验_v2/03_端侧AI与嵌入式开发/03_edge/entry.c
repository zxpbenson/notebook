#include "edge_model.h"
/* Fixed-width values at the Python/C boundary. No ownership is transferred. */
int vib_predict(const int16_t *x, size_t n, int32_t *out, size_t nout)
{
    if (!out || nout != 6) return -1;
    struct result r;
    int rc = predict(x,n,&r);
    if (rc != 0) return rc;
    out[0] = r.mad;
    out[1] = r.diff;
    out[2] = r.q0;
    out[3] = r.q1;
    out[4] = r.acc;
    out[5] = r.hit;
    return 0;
}
