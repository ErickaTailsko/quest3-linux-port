"""Evidence for six virtual CPUs; never modify CPU state."""
import re

PROBE = '''
for mask in possible present online; do
    value=$(cat "/sys/devices/system/cpu/$mask") || fail cpu-mask
    [ "$value" = 0-5 ] || fail cpu-count
done
log "VM CPU masks possible=0-5 present=0-5 online=0-5"
'''


def verify(console):
    secondary = list(re.finditer(rb'\bCPU(\d+): Booted secondary processor ', console))
    if sorted(m[1] for m in secondary) != [b'1', b'2', b'3', b'4', b'5']:
        raise ValueError('wrong secondary CPU set')
    markers = [b'psci: PSCIv1.1 detected in firmware.',
               b'SMP: Total of 6 processors activated.',
               b'Run /init as init process',
               b'q3-ram: VM CPU masks possible=0-5 present=0-5 online=0-5\n',
               b'q3-ram: FAILED: DT-role']
    offsets = [console.find(m) for m in markers]
    if (any(console.count(m) != 1 for m in markers) or offsets != sorted(offsets)
            or console.count(b'SMP: Total of ') != 1 or console.count(b'VM CPU masks') != 1
            or not offsets[0] < secondary[0].start() < secondary[-1].start() < offsets[1]):
        raise ValueError('inconsistent virtual SMP milestones')
