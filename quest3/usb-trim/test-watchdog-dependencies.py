"""Synthetic depmod diagnostics, no device or private files required."""
from watchdog_dependencies import verify
import watchdog_fixture as fixture

core = 'qcom_wdt_core.ko:'
guest = 'gh_virt_wdt.ko: qcom_wdt_core.ko'
pair = [guest, core]
verify(pair, [], '', '')
for sample in [
    (pair, [], '', 'depmod: WARNING: unresolved symbol\n'),
    ([core, 'gh_virt_wdt.ko:'], [], '', ''),
    (pair + [guest], [], '', ''),
    ([core, guest + ' other.ko'], [], '', ''),
    (pair, ['alias of:unexpected gh_virt_wdt'], '', ''),
]:
    try:
        verify(*sample)
    except ValueError:
        continue
    raise AssertionError('inconsistent depmod evidence accepted')
print('PASS isolated dependency index and five rejection controls')

hashes = dict(zip(fixture.NAMES, ('1' * 64, '2' * 64)))
start = b'q3-ram: VM watchdog class=1 virtual=1 parent=0 attrs=0\n'
rows = b''.join(f'q3-ram: VM fixture {name} sha256={sha}\n'.encode()
                for name, sha in hashes.items())
end = b'q3-ram: FAILED: DT-role\n'
marker = fixture.METADATA_MARKER
fixture.verify(start + rows + end, hashes)
fixture.verify(start + rows + marker + end, hashes, metadata=True)
for evidence in (start + rows + end, start + marker + rows + end,
                 start + rows + marker * 2 + end, start + rows + marker.replace(b'loaded=0', b'loaded=1') + end,
                 start + rows.replace(b'1' * 64, b'3' * 64) + marker + end):
    try:
        fixture.verify(evidence, hashes, metadata=True)
    except ValueError:
        continue
    raise AssertionError('incorrect module metadata receipt accepted')
print('PASS original and metadata VM receipts, five rejection controls')
