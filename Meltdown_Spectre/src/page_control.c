#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

/* Compare ordinary reads of the program's own page with two permission settings. */
static int observe(int deny) {
    long page_size = sysconf(_SC_PAGESIZE);
    if (page_size <= 0) return 1;
    unsigned char *page = mmap(NULL, (size_t)page_size, PROT_READ | PROT_WRITE,
                               MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (page == MAP_FAILED) { perror("mmap"); return 1; }
    page[0] = 7; /* public control value */
    if (mprotect(page, (size_t)page_size, deny ? PROT_NONE : PROT_READ) != 0) {
        perror("mprotect"); return 1;
    }
    pid_t child = fork();
    if (child < 0) { perror("fork"); return 1; }
    if (child == 0) {
        signal(SIGSEGV, SIG_DFL);
        volatile const unsigned char *public_byte = page;
        _exit(*public_byte == 7 ? 0 : 2);
    }
    int status;
    while (waitpid(child, &status, 0) < 0) {
        if (errno == EINTR) continue;
        perror("waitpid"); return 1;
    }
    if (munmap(page, (size_t)page_size) != 0) { perror("munmap"); return 1; }
    if (WIFEXITED(status)) printf("exit-%d", WEXITSTATUS(status));
    else if (WIFSIGNALED(status)) printf("signal-%d", WTERMSIG(status));
    else printf("other");
    return 0;
}

int main(void) {
    struct rlimit no_core = {0, 0};
    if (setrlimit(RLIMIT_CORE, &no_core) != 0) { perror("setrlimit"); return 1; }
    puts("pair,permission,outcome");
    for (int i = 1; i <= 10; ++i) {
        for (int pass = 0; pass < 2; ++pass) {
            int deny = (i + pass) % 2;
            printf("%d,%s,", i, deny ? "no-access" : "readable");
            fflush(stdout);
            if (observe(deny) != 0) return 1;
            putchar('\n');
        }
    }
    return 0;
}
