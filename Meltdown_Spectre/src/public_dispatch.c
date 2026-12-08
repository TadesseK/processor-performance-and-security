#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef uint64_t (*operation)(uint64_t);
static uint64_t add_value(uint64_t x) { return x + 17; }
static uint64_t mix_value(uint64_t x) { return (x << 1) ^ (x >> 5); }
static operation volatile choices[2] = {add_value, mix_value};

__attribute__((noinline))
static uint64_t run_dispatch(uint32_t count) {
    uint64_t total = 1;
    for (uint32_t i = 0; i < count; ++i)
        total = choices[i & 1](total); /* fixed public index, public arithmetic */
    return total;
}

int main(void) {
    const uint32_t calls = 5000000;
    struct timespec start, end;
    if (clock_gettime(CLOCK_MONOTONIC, &start) != 0) return EXIT_FAILURE;
    uint64_t checksum = run_dispatch(calls);
    if (clock_gettime(CLOCK_MONOTONIC, &end) != 0) return EXIT_FAILURE;
    int64_t elapsed = (int64_t)(end.tv_sec-start.tv_sec)*1000000000
                    + (end.tv_nsec-start.tv_nsec);
    printf("%" PRIu32 ",%" PRId64 ",%" PRIu64 "\n", calls, elapsed, checksum);
    return 0;
}
