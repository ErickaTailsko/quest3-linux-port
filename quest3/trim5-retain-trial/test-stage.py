"""Exercise the actual stage.c and stream.c against synthetic host grants."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
stream = here.parent / 'trim5-stream'
prefix, main = (stream / 'test-review.c').read_text().split('int main(void)')
prefix = prefix.replace('unsigned char aliases[7168][4096]', 'q3rl_u64 aliases[7168][512]')
prefix = prefix.replace('unsigned char (*)[4096]', 'q3rl_u64 (*)[512]')
main = main.split('assert(index == 7168')[0]
hooks = r'''
#define __init
#define __initdata
#define memzero_explicit(p,n) memset(p,0,n)
static unsigned int checks, fault, waits, samples;
#define SYS_CTR_EL0 1
static q3rl_u64 read_sanitised_ftr_reg(unsigned id) {
    assert(id==SYS_CTR_EL0 && samples==waits);
    samples++;
    if (fault==15) return 0;
    return (fault==14 && waits ? 5ULL : 4ULL)<<16;
}
static q3rl_u64 ktime_get_ns(void) {return 1ULL + waits*103000000ULL;}
static void msleep(unsigned ms) {
    assert(ms==100 && checks==4 && !waits && samples==1);
    waits++;
    if (fault==10) aliases[0][0]^=1;
    if (fault==11) aliases[6144+145][511]^=1;
    if (fault==12) aliases[6656][478]^=1;
    if (fault==13) pages[7167].reserved=1;
}
static int observe(const struct stream_state *s, const struct joint_record *r) {
    checks++;
    if (checks==2 && fault==2) pages[7167].mapped=1;
    if (checks==3) {
        if (fault==3) aliases[5919][511]^=1;
        if (fault==4) aliases[6144][0]^=1;
        if (fault==5) aliases[6656][478]^=1;
    }
    if (checks==4 && fault==6) pages[0].refs++;
    if (checks==7 && fault==7) aliases[6826][511]^=1;
    if (checks==8 && fault==8) pages[7167].reserved=1;
    if (checks==6 && !fault) {
        assert(s->phase==STREAM_OK);
        for (unsigned int i=0;i<3;i++) {
            assert(fwrite(r->pages[i]->address,1,s->geometry.slots[i].stage_bytes,stdout)
                   == s->geometry.slots[i].stage_bytes);
        }
        assert(!fflush(stdout));
    }
    return stream_review(s,r);
}
#define stream_review observe
#include "stage.c"
'''
tests = r'''
    struct stage_counts counts = {0};
    assert(index==7168);
    memset(aliases,0x77,sizeof(aliases));
    checks=waits=samples=0;
    if (fault==1) r.phase=JOINT_RELEASED;
    int ret=stage_trial(&s,&r,&counts);
    assert(s.phase==STREAM_STOP);
    for (unsigned i=0;i<sizeof(scratch);i++) assert(!scratch[i]);
    if (fault==1) assert(ret && !checks && !counts.written);
    if (fault==2) assert(ret==-EBUSY && counts.checked==6237 && !counts.written);
    if (fault>=3 && fault<=5)
        assert(ret==-EBADMSG && counts.written==6237 && counts.verified<6237 && !counts.cleared);
    if (fault==6) assert(ret==-EBUSY && counts.verified==6237 && !counts.cleared);
    if (fault==7) assert(ret==-EIO && counts.cleared==6237 && counts.zeros==6236);
    if (fault==8) assert(ret==-EBUSY && counts.zeros==6237);
    if (fault==9) assert(ret==-EBADMSG && !counts.written && checks==1);
    if (fault>=10 && fault<=12)
        assert(ret==-EBADMSG && counts.verified==6237 && counts.rechecked<6237 && !counts.cleared);
    if (fault==13) assert(ret==-EBUSY && !counts.rechecked && !counts.cleared);
    if (fault>=1 && fault<=6) assert(!waits && !samples && !counts.wait_ns);
    if (!fault || fault>=14) {
        assert(!ret && checks==8 && counts.checked==6237 && counts.written==6237 &&
               counts.verified==6237 && counts.rechecked==6237 && counts.cleared==6237 && counts.zeros==6237);
        assert(waits==1 && samples==2 && counts.wait_ns==103000000);
        assert(counts.line_before==(fault==15?0:64));
        assert(counts.line_after==(fault==15?0:fault==14?128:64));
    }
    for (unsigned i=0;i<7168;i++) {
        int used=i<5920 || (i>=6144 && i<6290) || (i>=6656 && i<6827);
        if (used && ((fault>=3 && fault<=8) || (fault>=10 && fault<=13))) continue;
        for (unsigned k=0;k<512;k++)
            assert(aliases[i][k] == (used && (!fault || fault>=14) ? 0 : 0x7777777777777777ULL));
    }
    assert(stage_trial(&s,&r,&counts)==-EINVAL);
}
int main(int argc,char **argv) {
    (void)argv;
    if (argc==2) {fault=9; exercise(); return 0;}
    for (fault=1;fault<=8;fault++) exercise();
    for (fault=10;fault<=15;fault++) exercise();
    fault=0;exercise();return 0;
}
'''


def run(real):
    with tempfile.TemporaryDirectory(dir='/tmp/opencode') as temp:
        tmp = Path(temp)
        src = tmp / 'fixture.c'
        src.write_text(prefix + hooks + 'static void exercise(void)' + main + tests)
        if real:
            provider = runpy.run_path(str(stream / 'test-stream.py'))
            files = provider['sources']()
        else:
            files = (bytes(22643200), bytes(595037), bytes(698776))
        for name, blob in zip(('image.bin', 'initrd.bin', 'template.bin'), files):
            (tmp / name).write_bytes(blob)
        for altered in ([True, False] if real else [True]):
            if real:
                template = bytearray(files[2])
                template[3804] ^= int(altered)
                (tmp / 'template.bin').write_bytes(template)
            exe = tmp / 'test'
            subprocess.run(['cc', '-DOPENSSL_API_COMPAT=0x10100000L', '-I', str(here), '-I', str(stream),
                            '-Wall', '-Wextra', '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                            str(src), str(here / 'inputs.S'), '-Wl,-z,noexecstack', '-o', str(exe),
                            '-lcrypto'], cwd=tmp, check=True)
            output = subprocess.check_output([exe, *(['invalid'] if altered else [])], timeout=30)
            if altered:
                assert not output
            else:
                start = 192 << 20  # synthetic grant only
                dt = provider['stage']['bind'](files[2], start, start + len(files[1]), len(files[1]))
                provider['stage']['verify'](output, (*files[:2], dt))
    print(json.dumps(dict(host_only=True, real_sources=real, invalid_source_rejected=True,
                          verified_bytes=len(output), fault_cases=15 if real else 1,
                          wait_simulated=True, second_readback=real,
                          device_written=False, boot_ready=False)))


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--real']):
        raise SystemExit('usage: test-stage.py [--real]')
    run(bool(sys.argv[1:]))
