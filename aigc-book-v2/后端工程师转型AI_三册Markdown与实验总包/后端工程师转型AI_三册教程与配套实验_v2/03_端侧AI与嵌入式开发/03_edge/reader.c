/* Fixed 260-byte records from wire.py. This is a file decoder, not a device driver. */
#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>
#include <string.h>
#include "edge_model.h"
enum { HOP = WINDOW_SIZE / 2, PACKET = 4 + HOP * 2 };

static int16_t read_le16(const uint8_t b[2])
{
    uint32_t u = (uint32_t)b[0] | ((uint32_t)b[1] << 8);
    int32_t s = u >= 32768u ? (int32_t)u - 65536 : (int32_t)u;
    return (int16_t)s;
}

static uint32_t read_le32(const uint8_t b[4])
{
    return (uint32_t)b[0] | (uint32_t)b[1] << 8 |
           (uint32_t)b[2] << 16 | (uint32_t)b[3] << 24;
}

static int replay(FILE *f)
{
    uint8_t buf[PACKET];
    int16_t x[WINDOW_SIZE];
    uint32_t last = 0;
    int have_last = 0, active = 0, count = 0;
    for (;;) {
        size_t bytes = fread(buf, 1, sizeof buf, f);
        if (ferror(f)) return 1;
        if (bytes == 0 && feof(f)) return 0;
        if (bytes != sizeof buf) return 2;
        uint32_t seq = read_le32(buf);
        if (have_last && seq <= last) return 3; /* no wrap in one file */
        if (have_last && seq - last != 1) {
            printf("gap %" PRIu32 " %" PRIu32 "\n", last+1, seq-1);
            count = 0;
            have_last = 0;
        }
        for (size_t i = 0; i < HOP; ++i)
            x[HOP+i] = read_le16(&buf[4 + 2*i]);
        if (have_last) {
            struct result r;
            int rc = predict(x, WINDOW_SIZE, &r);
            if (rc == -2) {
                count = 0;
                printf("invalid %" PRIu32 "\n", seq);
            } else if (rc != 0) {
                return 4;
            } else {
                printf("win %" PRIu32 " %d %d %d %d %" PRId32 " %d\n",
                       seq,r.mad,r.diff,r.q0,r.q1,r.acc,r.hit);
                count = r.hit != active ? count+1 : 0;
                if (count == 3) {
                    count = 0;
                    active = !active;
                    if (active) printf("event %" PRIu32 "\n", seq);
                }
            }
        }
        memcpy(x, x + HOP, sizeof x / 2);
        have_last = 1;
        last = seq;
    }
}

int main(int argc, char **argv)
{
    if (argc != 2) return 1;
    FILE *f = fopen(argv[1],"rb");
    if (f == NULL) return 1;
    int rc = replay(f);
    if (fclose(f) != 0 || fflush(stdout) != 0) return 1;
    return rc;
}
