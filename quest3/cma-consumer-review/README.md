# Default-CMA consumers — offline wiring review

`review.py` resolves memory-region phandles in an existing DT and compares a
captured config. It has no transport, module or allocation path.

The reviewed capture has one **explicit DT link** to linux,cma: the Qualcomm
DMA/IOMMU backend. This is not an exhaustive list of runtime consumers; generic
DMA users can fall back to the default CMA without an explicit DT link.

Eight Qualcomm CMA heaps point to dedicated pools, not linux,cma. This rules
out assigning their payload reservations directly to the default pool using
that binding; indirect DMA use and other allocators are not excluded.

Source candidates include Qualcomm's 256 KiB atomic DMA pool, generic atomic
DMA pools and two 256 KiB minidump buffers. Their successful allocation, physical
placement and current occupancy are **not measured**. No buffer may be freed
or driver disabled on the basis of this map.

`consumer-wiring.json` omits physical ranges, phandle values and unit addresses.
Tests cover dedicated/default/missing bindings, disabled ancestors, unresolved
or conflicting references and unsupported multi-region CMA heaps.

See [findings and next bounded observation](../../docs/reports/2026-12-04-default-cma-consumers-review.md).
The first authorized binding collection stopped at boot-before: the current
boot differs from diagnostic attempt 05. No driver bindings were read and no
subsequent device calls occurred. A separately scoped current-boot observation
could use stable before/after checkpoints, without attributing it to the old
attempt. See [capture stop](../../docs/reports/2026-12-04-consumer-bindings-boot-change.md).

The separately authorized current-boot collection 02 then observed one bound
device for each driver, with stable boot checkpoints and 430 output bytes.
Kernel/config/DT were not rechecked in that collection; current pool placement
and occupancy remain unknown. No new module/allocation/write/shutdown.
See [binding observation](../../docs/reports/2026-12-04-consumer-bindings-current-result.md).

The authorized profile confirmation used the same boot as bindings02:
release/config match, but the bounded raw-DT hash differs. No admission anchor
was changed and no further device commands followed. Current DT wiring and
reservation occupancy remain unconfirmed; a private DT comparison needs its
own scope. See [profile result](../../docs/reports/2026-12-04-consumer-profile-current-result.md).

The subsequently authorized private DT capture is complete (698,964 bytes).
Only RPC capabilities and matching unit-address changed (31 raw bytes);
RAM/CMA and consumer wiring are identical. A fresh private USB2 target DT was
generated offline and existing BusyBox/initramfs revalidated without overwriting
older candidates. No admission anchor changed or boot attempted.
See [current DT and BusyBox readiness](../../docs/reports/2026-12-04-current-dtb-and-busybox-readiness.md).
