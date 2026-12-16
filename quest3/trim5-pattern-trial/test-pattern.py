"""Exercise the exact C passes against independent host arrays and injected faults."""
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
stream = here.parent / 'trim5-stream'
fixture = (stream / 'test-review.c').read_text()
prefix, main = fixture.split('int main(void)')
prefix = prefix.replace('unsigned char aliases[7168][4096]', 'q3rl_u64 aliases[7168][512]')
prefix = prefix.replace('unsigned char (*)[4096]', 'q3rl_u64 (*)[512]')
main = main.split('assert(index == 7168')[0]
hooks = r'''
#define WRITE_ONCE(x,v) ((x) = (v))
#define memzero_explicit(p,n) memset(p,0,n)
static unsigned checks, fault;
static int observe(const struct stream_state *s, const struct joint_record *r) {
    checks++;
    if (checks == 2) {
        assert(aliases[0][0] == 0xa55a69c300000000ULL);
        assert(aliases[6144][0] == 0xa55a69c310000000ULL);
        assert(aliases[6656+170][511] == (0xa55a69c320000000ULL | (170<<10) | 511));
        if (fault == 2) aliases[6144][1] ^= 1;
    }
    if (checks == 3 && fault == 3) pages[6656].refs++;
    if (checks == 4 && fault == 4) aliases[6656+170][511] ^= 1;
    if (checks == 5 && fault == 5) pages[7167].mapped = 1;
    return stream_review(s,r);
}
#define stream_review observe
#include "pattern.c"
'''
tests = r'''
    struct pattern_counts counts = {0};
    assert(index == 7168);
    memset(aliases, 0x77, sizeof(aliases));
    checks = 0;
    if (fault == 1) pages[7167].reserved = 1;
    if (fault == 6) r.phase = JOINT_RELEASED;
    int ret = pattern_trial(&s, &r, &counts);
    assert((ret == 0) == (fault == 0));
    if (fault == 1 || fault == 6) {
        assert(!counts.written && aliases[0][0] == 0x7777777777777777ULL);
    } else if (fault == 2) {
        assert(ret == -EIO && counts.verified == 5920 && !counts.cleared);
    } else if (fault == 3) {
        assert(ret == -EBUSY && counts.verified == 6237 && !counts.cleared);
    } else if (fault == 4) {
        assert(ret == -EIO && counts.cleared == 6237 && counts.zeros == 6236);
    } else {
        assert(checks == 5 && counts.written == 6237 && counts.verified == 6237);
        assert(counts.cleared == 6237 && counts.zeros == 6237);
        assert(!fault || ret == -EBUSY);
    }
    for (unsigned i=0; i<7168; i++) {
        int used = i<5920 || (i>=6144 && i<6290) || (i>=6656 && i<6827);
        if (used && fault && fault != 1 && fault != 6) continue;
        for (unsigned k=0; k<512; k++)
            assert(aliases[i][k] == (used && !fault ? 0 : 0x7777777777777777ULL));
    }
    assert(pattern_trial(&s, &r, &counts) == -EINVAL);
}
int main(void) {
    for (fault=0; fault<=6; fault++) exercise();
    puts("PASS synthetic pattern: four passes, 931 untouched pages, corruption, ownership loss, replay");
}
'''
with tempfile.TemporaryDirectory(dir='/tmp/opencode') as tmp:
    exe = Path(tmp) / 'test'
    subprocess.run(['cc', '-I', str(here), '-I', str(stream),
                    '-Wall', '-Wextra', '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    '-x', 'c', '-', '-o', str(exe)], input=prefix + hooks + 'static void exercise(void)' +
                   main + tests, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
