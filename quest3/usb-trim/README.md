# Experimental USB-only target reduction, pass 1

## Trim5 — PSCI e PTYs em QEMU

Usar diretórios novos na raiz do projeto. O modo `--vm-pty` sem a variante
Unix98 exige a falha conhecida no alocador antigo como controle negativo.
Omitir `--vm-smc` seleciona a configuração HVC padrão do QEMU.

```sh
python3 quest3/layout-review/trim5_cpu_topology.py
python3 quest3/usb-trim/build_metadata_busybox.py --devpts-only --out private-diagnostics/bb-unix98-new
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --pstore-check split --watchdog-class --six-cpus --vm-smc --vm-pty --out private-diagnostics/pty-original-new
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --pstore-check split --watchdog-class --six-cpus --vm-smc --vm-pty --devpts-busybox private-diagnostics/bb-unix98-new --out private-diagnostics/pty-unix98-new
```

O perfil `devpts` de `quest3/virt-ecm/diagnostic_layout.py` reconstrói o
pacote de 142 páginas com o binário revisado de `trim5-busybox-devpts-01`.
[Resultados e limites](../../docs/reports/2026-12-18-trim5-smp-pty.md).

## BusyBox de inspeção de módulos em QEMU

Usar dois diretórios novos. Requer os mesmos insumos privados do ensaio
`--watchdog-files` e o `depmod` do host.

```sh
python3 quest3/usb-trim/build_metadata_busybox.py --out private-diagnostics/busybox-inspection
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --pstore-check split \
  --watchdog-class --watchdog-files --metadata-busybox private-diagnostics/busybox-inspection \
  --out private-diagnostics/vm-inspection
```

O build confere a configuração, os hashes de entrada e os 29 applets sob
QEMU user. O ensaio de sistema exige o hash do binário revisado; outra
toolchain pode gerar um binário diferente. A reprodução do initramfs
original usa o BusyBox original. Só a imagem de diagnóstico emprega a
variante com `modinfo` e `lsmod`. O índice de dependências conferido pelo
host é adaptado para os dois arquivos `.bin` em `/vm-fixtures`.
Os arquivos são dados de teste, sem tentativa de inserção.

## Índice de módulos — revisão local

`python3 quest3/usb-trim/watchdog_dependencies.py` exige as evidências
privadas de novembro e o build trim5. Confere o vínculo histórico do
dispositivo de plataforma e compara índices `depmod` temporários com e
sem o núcleo Qualcomm. Não consulta o aparelho nem carrega módulos.
[Resultados e limites](../../docs/reports/2026-12-17-trim5-peripherals.md).

## Trim5 — arquivos de watchdog como dados de teste

```sh
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --pstore-check split --watchdog-class --watchdog-files --out private-diagnostics/vm-watchdog-files
```

Requer o build privado auditado `trim5-watchdog-build-01` e uma saída nova.
`watchdog_fixture.py` confere o manifesto, a ABI e a seleção pelo DT06.
O initramfs de diagnóstico inclui os dois arquivos selecionados como dados
`.bin` de leitura em `/vm-fixtures`, fora de `/lib/modules`. Em cada boot,
o BusyBox verifica a ausência das duas entradas em `/sys/module` e calcula
os dois SHA-256. O host compara os resultados com os originais.
Não testa carregamento ou funcionamento dos módulos.

## Trim5 — classe de watchdog e recuperação do diagnóstico

```sh
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --pstore-check split --watchdog-class --out private-diagnostics/vm-watchdog-class
```

Use uma saída nova. O controle exige dois boots virtuais, inicialização do
`softdog`, uma entrada virtual de classe sem vínculo `device` e sem os quatro
atributos consultados no Android. Não abre dispositivos de watchdog.
[Interpretação](../../docs/reports/2026-12-17-trim5-peripherals.md).

## Trim5 — recuperação de console pelo próprio BusyBox em QEMU

```sh
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --pstore-check pair --out private-diagnostics/vm-pstore-pair
```

O modo `pair` usa dois processos QEMU consecutivos com a mesma RAM virtual
em arquivo temporário. O primeiro boot confirmou ausência de registro anterior.
O segundo montou `pstore` e calculou com BusyBox o SHA-256 de
`/sys/fs/pstore/console-ramoops-0`. O hash coincidiu com o dos 13.131 bytes
extraídos do console do primeiro boot pelo host. Não se copiou o log entre
boots. O arquivo de RAM é descartado ao final.

Controles separados: `empty` confirmou ausência em RAM nova; `previous`
recuperou 13.164 bytes de uma captura virtual fixada por hash do teste EL0.
Os três modos usaram o mesmo initramfs de diagnóstico e chegaram à falha
esperada `DT-role` depois da consulta. O initramfs original também iniciou
o BusyBox em uma VM separada.

Dois modos adicionais também usam dois boots com a RAM mantida pelo host:

- `--pstore-check wrapped`: console de 4 KiB. O cabeçalho ocupa 12 bytes.
  O leitor do host reordena os 4.084 bytes úteis a partir do cursor, como
  `fs/pstore/ram_core.c:persistent_ram_save_old`. O hash no segundo boot
  coincidiu com o da cauda reordenada do primeiro. A ordem bruta e rotações
  deslocadas por um byte deram hashes diferentes. A mensagem `DT-role`
  sobreviveu, mas o início do log foi sobrescrito. Os demais modos continuam
  exigindo console linear completo.
- `--pstore-check split`: reproduz apenas as dimensões do nó ramoops comum
  à captura 06 e ao DT preparado. Usa a base da VM, nunca a do aparelho.
  A reserva tem 576 KiB e as propriedades `record-size`, `console-size`,
  `ftrace-size` e `pmsg-size` indicam 128 KiB cada. Em `fs/pstore/ram.c`
  (`ramoops_probe` e `ramoops_init_przs`), sobram 192 KiB para dmesg.
  A divisão inteira por 128 KiB cria um único registro que recebe os
  192 KiB inteiros. O console começa portanto a 192 KiB do início da
  reserva. Nessa posição o host leu 13.128 bytes do primeiro boot e
  confirmou o mesmo SHA-256 informado pelo BusyBox no segundo.

Os testes não demonstram retenção após reset físico, comportamento do
firmware, USB ECM ou recuperação pelo sistema original do Quest.

## Pass 4 completed (size optimization only)

Trim4 changes only the compiler optimization choice from `-O2` to `-Os`;
all other normalized settings match trim3. Separate Image build passed checks:
effective image_size is **26.75 MiB**, down 4.5 MiB. The existing rounded Image
request becomes **28 MiB**. No CMA availability or ownership is implied. Use the strict
`tools/verify-usb-trim4.py` after completion, not merely the baseline checks.
See [preparation and build records](../../docs/reports/2026-11-30-usb-trim4-preparation.md).
See [measured result and next gate](../../docs/reports/2026-11-30-usb-trim4-result.md).
Current private DT target and existing BusyBox/initramfs were checked offline.
No new device operation, payload, boot, commit or push.

## Pass 3 completed

trim3.fragment removes embedded BTF, all-section data symbol names and KUnit.
Function kallsyms, host DWARF/frame pointers, pstore, checked hardening and
USB/QMP providers are retained. The target is an effective Image at most
32 MiB for the separately reviewed default-CMA route. The separate Image build
passed checks: image_size is 31.25 MiB, down 4.6875 MiB from trim2.
The 0.75 MiB size margin is not spare CMA capacity: the rounded Image request
still uses all nominal 32 MiB. Separate Image/initrd/DT requests total 36 MiB;
the combined window still does not fit. No pool availability, ownership or
boot readiness is inferred; no allocator was called or device boot attempted.
Use `--profile usb-trim3` with a new output/release. See
[preparation and tradeoffs](../../docs/reports/2026-11-17-usb-trim3-preparation.md).
See the [measured result](../../docs/reports/2026-11-17-usb-trim3-result.md) and
trim3-verification.json, trim3-geometry.json, trim3-allocation-assessment.json
and trim3-comparison.json. Artifacts and host DWARF were archived privately.

## Pass 2 completed

trim2.fragment removes extra networking and disk/network filesystem consumers
from the measured trim1 baseline, without removing storage/DMA controllers.
Prepared config/diff/metadata and result files are included. The separate trim2
Image build passed artifact checks; image_size is 35.9375 MiB, still above the
historically observed 24 MiB run. No device boot was attempted. Use `prepare-usb-trim.py
--profile usb-trim2` and a distinct output/release; see the project trim2 report.

## Completed pass 1

Status: trim1 Image build completed and artifact checks passed. image_size is
39.125 MiB, down from 43.125 MiB but still larger than the historical 24 MiB
MOVABLE run. No device boot or page ownership was established. See
trim1-verification.json, trim1-geometry.json and trim1-comparison.json.

Baseline: completed QMP candidate, `quest3/configs/ram-first-qmp.config`.
Trial config: `quest3/configs/usb-trim1.config`.
Plan: trim1.fragment; generated checks/diff: trim1-preparation.json and
trim1-config.diff. None changes the stock kernel or the existing candidate.

## Deliberately removed

Video/media/display core, HID/USB HID/joysticks, wireless/Bluetooth, IPv6,
netfilter and USB mass storage. This is for direct isolated USB ECM + static
IPv4 BusyBox, not a general Android, desktop or routed-network kernel.
It has no netfilter firewall; retain the isolated development-link restriction.

The GKI convenience root and selected display/media/wireless selectors had to
be removed because they re-enabled unwanted subsystems. GKI module compatibility
is not a goal for this standalone target; do not mix vendor stock modules with it.

Audio is RETAINED in pass 1. An earlier draft removed it but demoted the shared
DMA_VIRTUAL_CHANNELS framework to a module. That draft was rejected rather than
enabling an unrelated DMA hardware driver to force the framework built-in.

## Guards

The preparation script verifies the existing explicit USB/provider fragment,
QMP/AOSS, IPv4, configfs/ECM, RAM filesystems, pstore and shared DMA remain
built-in. CFI/SCS/Full LTO/MODVERSIONS are required. It also checks baseline
SELinux, seccomp and selected hardening settings remain unchanged.
These checks are not proof of full hardware dependency closure.

## Reproduction

Prepare sources/toolchain/pahole and the reviewed host OpenSSL patch as in
docs/BUILD.md. Use a NEW output directory:

```sh
python3 tools/prepare-usb-trim.py --out .work/usb-trim1-new-out
Q3_OUT="$PWD/.work/usb-trim1-new-out" \
Q3_LOCALVERSION=-gd7102a837402-q3-usb-trim1 \
  tools/q3make -j2 HOSTCFLAGS=-DOPENSSL_NO_ENGINE Image
```

This build requests Image only, not the full module set. After successful
completion, check the new artifact with:

```sh
python3 tools/verify-qmp-candidate.py --out .work/usb-trim1-new-out \
  --profile usb-trim1 --image-only
```

Image-only verification uses vmlinux.symvers and does not claim complete module
build/ABI validation. Measure image_size, not just file size, and recompute
geometry. Even if it fits a previously sampled MOVABLE run, that sample is
historical; full PFN validity, ownership and DMA/shutdown remain unproven.
## Trim5 — comparação de MTE em duas VMs

Teste opcional local em QEMU system 11.1.3, `virt`, TCG, `max`, duas CPUs.
Requer o executável fixado em `private-diagnostics/trim5-el0-build-01/`,
o build trim5, BusyBox, o initramfs original e GNU cpio. Usar diretórios
de saída novos. A cópia de diagnóstico adiciona o executável ao initramfs
da VM; não substitui o arquivo de staging.

```sh
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --cache-el0 off --out private-diagnostics/vm-off
python3 quest3/usb-trim/qemu-smoke.py --trim5 --diagnostic-init --cache-el0 on --out private-diagnostics/vm-on
python3 quest3/usb-trim/compare-el0.py private-diagnostics/vm-off private-diagnostics/vm-on
```

Com a mesma Image e o mesmo initramfs de diagnóstico, DminLine e CWG
foram 64 bytes nas duas VMs. Só com MTE ligado o kernel registrou
`Memory Tagging Extension` e o processo recebeu `HWCAP2_MTE=1`.
Resultados de QEMU user-mode não são perfis equivalentes ao sistema completo.

Ambos os boots avisaram que o console inicial não abriu. Mesmo assim,
os registros ramoops da VM preservaram a chegada do BusyBox, a leitura EL0
e a falha esperada `DT-role` (sem controlador do Quest). O comparador
rejeitou quatro alterações simuladas nos registros. Nada disso determina
MAIR ou atributos de páginas no aparelho, nem valida PoC ou USB real.
