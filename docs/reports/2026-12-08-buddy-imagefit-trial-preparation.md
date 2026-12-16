# Ensaio buddy adjacente: módulo e runner preparados, sem execução no Quest

## Resultado concreto

Implementado wrapper one-shot para o núcleo existente, construído e inspecionado
ELF protegido, preparado runner com parser próprio e testes de freeze.
**Nenhum comando ADB, transferência, carga ou alocação no Quest nesta etapa.**

| Artefato | Valor |
|---|---|
| Módulo separado | q3_buddy_trial.ko |
| Bytes | 394.016 |
| SHA-256 | `7464c6a8ea4f53bfbcef6c44ba7f8403a20058fd8435cd458b7650dcf31d4d31` |
| Vermagic | 5.10.246-gd7102a837402 SMP preempt mod_unload modversions aarch64 |
| Imports versionados | 20, CRC/provedor/namespace stock conferidos |
| Storage de ownership | allocation, 144 bytes em .bss |
| Tamanho da transação | até sete blocos de ordem 10 / 4 MiB |
| Concessões diretas simultâneas | até 28 MiB, não limite do impacto transitório do kernel |
| Payload / staging / handoff | Nenhum |
| Validação no aparelho | Pendente |

Artefato em `.work/buddy-imagefit-trial-module-src-01/q3_buddy_trial.ko`.
O core antigo e seu objeto compile-only permanecem preservados.

## Contrato do wrapper

Parâmetros somente run_once e attempt hexadecimal de 32 caracteres; ambos
obrigatórios. Guardas de plataforma/proteções, máquina Eureka/Anorak e página
4 KiB. Criação do report/sysfs antes de qualquer pedido de memória.

Apenas module init chama o core, mantendo lifetime de execução pelo loader.
Se sete concessões próprias formarem uma união física contígua, registrar o
fit e **devolver imediatamente** os sete handles originais com ordem 10.
Se houver falha parcial, gap ou geometria inválida, o core desfaz suas próprias
concessões conhecidas. Não usar free_contig_range ou um release de ordem 13.

Se houver alias/handle duvidoso, conservar os handles/core e a self-reference.
Não retornar erro de init que descarte esse estado. Falha de formatação com
residual mantém módulo pinado e report indisponível; o runner deve congelar,
sem segunda leitura, tentativa de release ou unload forçado.

O report não publica PA/PFN/capability. Leitor só retorna conteúdo completo
após acquire-load do ready. Exit só remove o report; não libera páginas.
Force load/unload está desabilitado no perfil aceito.

## Build e inspeção

- Kernel fonte permanece com somente o ajuste host revisado em extract-cert.c.
- Preparação original copiada, sem hardlinks, para O= novo
  `.work/buddy-imagefit-trial-stock-out-01/`; 2.336 arquivos originais conferidos.
- Core .c/.h e wrapper/Makefile copiados para M= novo.
- Clang/LLD Android 14 r450784e, ferramentas registradas; build restrito ao módulo.
- Full LTO, CFI estrito/cross-DSO, SCS/x18, stack protector e PAC/BTI
  conferidos nos dois comandos de compilação e ELF. A exceção CFI da unidade
  .mod.c é a do Kbuild stock, não desproteção adicionada.
- Import policy explícita, não aprendida automaticamente do ELF. Não há
  imports CMA/ACR, lookup privado, mapping, cache publication ou shutdown.

A primeira invocação manual do verificador rejeitou a tabela de referência
alternativa por hash de proveniência. Usou-se então a tabela exata já vinculada
à preparação, `quest3/inputs/quest3-llvm-config.bOyxO7/Module.symvers`, SHA
`c250004c0e4ac84ca2d83797109f08d7adf31b9c76450dd5a4fcc996b0a48078`.
Não se alterou o hash esperado nem relaxou o verificador para aceitar a outra.

Pontos de inspeção relativos às seções do ELF, não endereços do aparelho:

| Função / ponto | Observação |
|---|---|
| acquire, .text+0x32c | try_module_get antes do primeiro pedido |
| acquire, .text+0x378 | __alloc_pages_nodemask, ordem 10, GFP 0x12cc0 |
| acquire, loop .text+0x354–0x35c | stride de handle 8, limite 56: até sete chamadas |
| acquire, .text+0x37c | NULL sai antes de novo pedido |
| acquire, .text+0x3a0–0x3a8 | handles/PA/count armazenados antes de continuar |
| release, .text+0x120–0x194 | lista inteira validada antes do primeiro free; dúvida congela |
| release, .text+0x1a8 | __free_pages com handle original e ordem 10 |
| init, .init.text+0x128 / +0x150 | aquisição única, release explícito somente se fit |
| report_show / cleanup_module | sem chamadas ao allocator ou release |

Marcadores PAC/SCS/BTI, versões e callsites são evidência parcial ligada ao ELF,
**não** prova automática completa de CFG, ausência de todo fault, equivalência
binária stock, prazo duro ou sucesso da alocação em hardware.

## Runner, âncoras e testes

Runner separado: `quest3/buddy-imagefit-trial/runner.py`. Reutiliza apenas o
motor foreground já revisado em namespace Python privado. Não altera runners
CMA ou guards consumidos. Parser próprio de estados buddy, não o parser CMA.

Exige hash exato do módulo, release/config stock e novo raw DT capturado/revisado:
`521dfc227194c204caa2838349f92d653c064bce9aeea7c8e509aec3064d87d8`.
Hash fixo deste novo runner, sem argumentos arbitrários, normalização ou
aceitação silenciosa das duas âncoras anteriores.

Guard de autorização novo/fixo/exclusivo e journal durável antes de cada ação.
Somente uma transferência e inserção; relatório canônico do attempt correto.
Unload normal exige resultado sem residual, report ainda igual e refcnt zero.
Cleanup somente do arquivo próprio com hash e diretório próprio com identidade
confirmada. Em erro ou conclusão incerta, **nenhum** comando posterior.

Suíte reexecutada: **101 grupos aprovados, zero falhas/ignorados**:

- Corpos reais wrapper/core com mocks/UBSan: opt-in/token/máquina, setup antes
  do allocator, leitor durante o init, sete falhas parciais, gap, pin, freeze,
  formatação falha e exit sem release.
- Parser/ADB fake: sucesso/recusas, resíduos, hashes antigos recusados antes
  de transferência, guard consumido, timeout em todos os passos, erros de
  frames/transporte, perda do journal/capture e nenhuma ação posterior.
- ELF sintético: imports/CRC/provedor/namespace, bounds, storage/lifecycle,
  callsites, reader/exit, PAC/SCS/BTI, flags, parâmetros e mutações negativas.

Os testes não contam como aquisições no Quest. O relatório compartilhado
allocation_pair_observed só será true num resultado real completo de fit/release;
isso não reterá destinos nem aprovará boot.

## Próximo gate: consentimento específico para o ensaio

Escopo proposto, **ainda não executado**:

1. Confirmar um único Quest selecionado, root já disponível, release, config,
   hash DT exato, boot estável e ausência do módulo/report.
2. Transferir somente este .ko para diretório temporário novo e conferir bytes/hash.
3. Uma inserção que faz **no máximo sete pedidos de 4 MiB**, uma transação,
   sem retry/escalada; report de contiguidade e liberação imediata dos próprios
   blocos. Sem payload, drivers de terceiros, flash, reset ou handoff.
4. Apenas após conclusão conhecida/sem residual: unload normal e remoção
   guardada do arquivo/diretório próprios; checkpoint de boot final.

Pode haver reclaim/compaction e demora. Timeout do ADB **não cancela** o kernel.
Qualquer conclusão incerta/residual congela o restante, inclusive leitura e
cleanup. Um NULL/gap é resultado válido, não permissão para tentar novamente.

Consentimento para continuar o porte não foi tratado como consentimento para
essa nova carga/transação de memória. É necessário confirmar o escopo acima.
Mesmo sucesso não é BusyBox no Quest: ainda faltam retenção/staging, initrd/DT,
cache/lifetime/quiescência, entrada ARM64 e logs recuperáveis.

Evidência: `private-diagnostics/buddy-imagefit-trial-build-01/`.
Sem commit/push, alteração do Image/kernel/proteções, shutdown ou device commands.
