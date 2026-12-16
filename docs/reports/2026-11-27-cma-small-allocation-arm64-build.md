# Ensaio CMA 2 MiB — build ARM64 isolado e inspeção do artefato

**Build stock concluído, retorno zero; sem warning/error no log.**
Não houve ADB, transferência, carga do módulo, aquisição/liberação real de RAM,
mudança de privilégios, reset ou handoff. Continuação da
[implementação host](2026-11-27-cma-small-allocation-source-host.md).

## Artefato concreto

| Item | Resultado |
|---|---|
| Módulo novo | `q3_cma_small.ko`, 290.808 bytes |
| SHA-256 | `6f14aed728153e3a6f91c4799ad5b0bee3886e8531a47d55a4c016dfc01075b4` |
| ELF | AArch64 ELF64 little-endian REL |
| Vermagic | `5.10.246-gd7102a837402 SMP preempt mod_unload modversions aarch64` |
| Imports versionados | 29; CRC/provedor vmlinux/namespace conferidos na tabela stock |
| Dependências de outros módulos | Nenhuma declarada no artefato |
| Pedido implementado | 512 páginas de 4 KiB, align=9, uma chamada externa, release imediato |
| Execução/aprovação runtime | Não |

Artefato em `.work/cma-small-module-src-01/q3_cma_small.ko`, preservado também
na evidência privada. Não substituir pelo .ko de identidade: são módulos e
contratos diferentes. O comentário inicial do fonte foi escrito antes do build;
o estado atual do artefato está registrado aqui e no JSON, não naquele comentário.

## Isolamento e procedência

- Kernel fonte `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`; diff tracked continua
  somente o ajuste host já revisado de `scripts/extract-cert.c`.
- Clang/LLD Android 14.0.7 r450784e, executáveis/versões registrados por hash.
- Preparação original `.work/cma-identity-stock-out/` copiada, sem hardlinks,
  para **`.work/cma-small-stock-out-01/`**.
- Fonte/Makefile revisados copiados para **`.work/cma-small-module-src-01/`**.
  Nenhuma saída do build foi gravada no diretório fonte público do módulo.
- Todos os 2.336 arquivos e o symlink source da preparação original foram
  reconferidos; conjunto de arquivos e diff tracked do kernel preservados.
- Config/symvers mantêm hashes stock preparados conhecidos; kernel.release
  confere. Headers, asm offsets, scripts e profile nomeados pelas dependências/
  comandos foram inventariados: 776 caminhos de inputs existentes.
  Não alegar cobertura transitiva de todo ambiente apenas por esse inventário.

Build restrito ao módulo isolado via `tools/q3make`, `-j2`, O=/M=/toolchain/
LOCALVERSION explícitos, `V=1`, ajuste HOSTCFLAGS conhecido para OpenSSL.
PID/PGID/argv/ambiente selecionado/log/status final foram registrados.
Não reconstruídos Image, kernels trim ou módulos gerais.

## Proteções, imports e código final

O novo verificador read-only `tools/verify-cma-small-module.py` reusa somente
primitivas existentes de ELF/flags, sem alterar a política do módulo de
identidade. Sua allowlist é específica e explícita, não derivada automaticamente
dos imports para aprovar o próprio artefato.

CFI estrito/cross-DSO, SCS/x18, Full LTO, stack protector, MODVERSIONS e
`-mbranch-protection=pac-ret+leaf+bti` estão presentes na config/comandos
efetivos. A unidade `.mod.c` continua com a exceção CFI do Kbuild stock,
verificada separadamente; não foi introduzida desproteção no fonte do ensaio.
Static_asserts de reserved_mem agora compilaram contra os headers preparados.

Além do par cma_alloc/cma_release, foram revisados:

- `try_module_get`/`module_put`: self-reference do ensaio, exports stock.
- `ktime_get`: import efetivo do wrapper inline ktime_get_ns.
- `memstart_addr`: dado arquitetural exportado usado pelo cálculo page_to_phys;
  `arch/arm64/include/asm/pgtable.h:27` define vmemmap em função dele.
  Isso é conversão de metadados da página retornada, não leitura física do payload.
- APIs OF/kobject/sysfs, parâmetros e instrumentação normais, sem imports de
  lookup privado, MMIO, shutdown, DMA sync, cache leaf ou outro allocator.

As funções de identidade/aquisição foram inlined pelo LTO em init_module.
Ausência de seus nomes não demonstra remoção do fluxo. O disassembly com
features PAC/BTI/RCpc habilitadas foi preservado para evitar confundir hints/
alternatives não decodificados pelo modo default com instruções inexistentes.

## Revisão ligada a este ELF

Offsets são relativos a `.init.text`, não endereços do Quest:

| Evidência final | Observação |
|---|---|
| `try_module_get` em 0x478 | Retorno falso desvia antes de CMA; referência própria obtida antes da aquisição |
| `cma_alloc` em 0x4b4 | Call direto único; count 512, align 9 e GFP composto presentes nos argumentos |
| `.bss+0x30` e `.bss+0x38` | Storage core dos handles area/page; retorno da aquisição é guardado |
| `cma_release` em 0x554 | Call direto único; area/page originais recarregados e count 512 |
| Teste do release em 0x578 | False desvia para erro em 0x600 sem limpar page/held e sem module_put |
| `module_put` em 0x598 | Caminho de NULL ou release bem-sucedido; sucesso limpa page/held |
| Formatação em 0x264 | Erro/tamanho excessivo testa held antes de retornar erro de init; residual conserva módulo |
| `report_show` em `.text` | Acquire load do ready e somente sysfs_emit; não chama allocator |
| `cleanup_module` em `.exit.text` | Testa held/pinned; somente remove sysfs/kobject, sem release adicional |

Objetos persistentes ficaram em `.bss`, não `.init.data`. Landing pads CFI
possuem BTI c; corpos C observados possuem PACIASP/AUTIASP e save/restore SCS.
Parser/verificador confirma marcadores, bounds e call sites; **não é prova
automática completa de CFG, tradução, runtime ou retorno em qualquer corrupção**.
Normal unload e semântica das APIs ainda não foram testados no stock em execução.

## Regressão e próximo limite de autorização

Novo teste `tools/test-cma-small-module.py` cobre ELF sintético e mutações de
bounds/imports/CRC/provedor/namespace, storage init/core, calls extras/indiretas,
PAC/BTI ausentes, flags/config divergentes e procedência inconsistente.
Marcadores locais PASS não habilitam deployment; flags runtime permanecem falsas.
Suíte completa após este incremento: **81 grupos aprovados, zero falhas/skips**.

Próxima etapa funcional é preparar a execução única deste artefato, com runner
revisado, privilégio explícito, âncoras mínimas do boot e conclusão inequívoca.
Ela envolve escrita de arquivo, carga kernel e possível migração/reclaim:
**não é abrangida pela autorização anterior de coleta read-only**.
Ainda é necessário consentimento específico antes de qualquer transferência/
carga ou teste de root. Até inserção esperando recusa continua fora deste build.

O ensaio 2 MiB não prova que os 32 MiB do Image estão disponíveis; falha de
release conserva módulo/páginas para revisão e não possui recuperação automática.
Timeout não cancela o kernel, que pode continuar; ações posteriores congelam.
Sem intervenção em drivers, hotplug, watchdog, QMP, partições ou boot.

Resumo público: `quest3/cma-small-allocation/build-verification.json`.
Evidência: `private-diagnostics/cma-small-allocation-arm64-build-01/`.
B0 do leaf PENDING; progresso ~40% subjetivo. Sem commit/push.
