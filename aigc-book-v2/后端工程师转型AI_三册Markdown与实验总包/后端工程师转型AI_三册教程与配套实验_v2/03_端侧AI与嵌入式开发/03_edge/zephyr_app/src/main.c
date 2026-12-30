#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>
#include "edge_model.h"
#include "golden.h"

int main(void)
{
    int id = check_golden();
    if (id == 0) {
        printk("VIB GOLDEN PASS\n");
    } else {
        printk("VIB GOLDEN FAIL at case %d\n", id);
    }
    return id;
}
