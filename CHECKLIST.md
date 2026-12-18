# Checklist atual do porte Quest 3

Legenda: `[x]` concluído no escopo indicado; `[ ]` pendente. Compilação,
simulação, teste em hardware e validação de boot são evidências diferentes.

## Progresso global — atualização de 2026-12-18

**Estimativa: ~40% do objetivo final (faixa subjetiva de 35–45%).** Não é
medição formal, proporção de caixas marcadas, estimativa de tempo restante ou
indicação de prontidão para boot. A parte restante concentra os maiores riscos.

- Preparação offline avançada: candidatos kernel/initramfs/DT, ferramentas,
  revisão de fontes/ABI e modelos de layout, fases e cobertura preservados.
- Última suíte: **135 grupos host aprovados, zero falhas/ignorados**. Isso não
  comprova posse de RAM, lifetime, publicação física de cache ou handoff no alvo.
- Trim5 no Quest: **24 + 2 + 2 MiB** concedidos simultaneamente. Cópia,
  releitura e retenção temporária verificadas; blocos zerados e devolvidos.
  Nenhum destino ficou reservado. Boot nativo ainda pendente.
- Trim4 medido: Image **26,75 MiB**, pedido de **28 MiB** no perfil vigente;
  somente -O2→-Os, sem cortes de recursos/proteções. Ensaio anterior de 31,25 MiB
  retornou NULL; ensaio separado de **28 MiB também NULL**, cleanup confirmado.
  Capacidade para a Image trim4 não demonstrada; nenhum destino retido.

### Prioridades restantes

- [x] Correlacionar os 47 membros IOMMU, o UDC e os 67 canais DMA com os
  nós dos dois DTs. Mapeamentos ativos e exclusão de DMA continuam pendentes.

- [x] Comparar as políticas QSMMUv500 dos clientes nos dois DTs e conferir
  o tipo padrão do USB observado, sem inferir mapeamentos ativos.

- [x] Consultar os tipos padrão dos 45 grupos IOMMU, o vínculo do UDC e
  o indicador de software Gunyah no Quest. Atividade DMA e temporizador
  físico continuam sem medição direta.

- [x] Conferir topologia de CPU, caches e PSCI; iniciar trim5 com seis CPUs
  em QEMU via HVC e SMC, recuperando o console anterior.
- [x] Reproduzir falha de PTY BSD no BusyBox original e validar a variante
  Unix98 de 27 applets. [Evidência](docs/reports/2026-12-18-trim5-smp-pty.md).
- [ ] Reavaliar o pacote Unix98 de 142 páginas antes de qualquer uso físico.
  Não reutilizar o layout de 146 páginas ou autorizações anteriores.

- [x] Trim5: 23,125 MiB efetivos; pedido de 24 MiB. BusyBox atingido em
  QEMU com os dois initramfs. `docs/reports/2026-12-16-trim5-sizing.md`.
- [x] Preparar ensaio de 24 MiB com release imediato, verificação ELF e
  transporte simulado. `quest3/cma-trim5fit/README.md`.
- [x] Concessão e devolução de 24 MiB no Quest confirmadas, 22 etapas conhecidas,
  sem retenção. `docs/reports/2026-12-16-trim5fit-result.md`.
- [x] Preparar e testar em host a coexistência de três concessões e a devolução
  inversa. `quest3/trim5-joint-fit/README.md`.
- [x] Confirmar no Quest a geometria conjunta 24+2+2 MiB com devolução imediata.
  Ensaio 03: `quest3/trim5-joint-fit/runtime-verification.json`.
- [x] Cópia e releitura dos arquivos reais em arrays host com posse simulada,
  zeros, sentinelas e DT ajustado. `quest3/trim5-staging/README.md`.
- [x] Verificação em três passagens com 4 KiB de scratch e fontes seladas
  no host. Módulo de inspeção de metadados compilado e verificado offline.
- [x] Conferir os metadados das concessões reais: 7.168 páginas aprovadas,
  três blocos devolvidos. `quest3/trim5-map-trial/runtime-verification.json`.
- [x] Validar offline padrão sintético, releitura e zeragem nas 6.237 páginas
  de staging. `quest3/trim5-pattern-trial/README.md`.
- [x] Confirmar escrita, releitura e zeragem no Quest em uma nova concessão.
  Quatro passagens completas: `quest3/trim5-pattern-trial/runtime-verification.json`.
- [x] Preparar módulo privado de staging dos arquivos reais. Conferir as cinco
  passagens no host. `quest3/trim5-stage-trial/README.md`.
- [x] Confirmar cópia, SHA-256, zeragem e devolução dos três destinos no Quest.
  `quest3/trim5-stage-trial/runtime-verification.json`.
- [x] Preparar ensaio de retenção com SHA-256 antes e depois de uma pausa
  e amostras informativas de DminLine. `quest3/trim5-retain-trial/README.md`.
- [x] Verificar a retenção temporária no Quest: 102,75 ms de pausa, duas
  releituras íntegras. `quest3/trim5-retain-trial/runtime-verification.json`.
- [x] Conferir no host os limites das três extensões do trim5 sob seis hipóteses
  de linhas alinhadas. `quest3/layout-review/trim5_cache_bounds.py`.
- [x] Conferir os atributos previstos pelos headers ARM64 com controle negativo
  em Full LTO. `docs/reports/2026-12-16-trim5-map-contract.md`.
- [x] Testar amostragem EL0 de DminLine, CWG e HWCAP2_MTE em dois perfis
  QEMU. `docs/reports/2026-12-16-trim5-cache-el0.md`.
- [x] Medir no Quest em EL0: DminLine e CWG de 64 bytes, HWCAP2_MTE=0.
- [x] Comparar o anúncio de MTE pelo trim5 com a amostra EL0 em duas VMs
  e conferir os registros ramoops com `quest3/usb-trim/compare-el0.py`.
- [x] Recuperar o console anterior via pstore no BusyBox entre dois boots
  QEMU com a mesma RAM virtual e validar o SHA-256 contra a leitura do host.
- [x] Verificar em QEMU a recuperação da cauda de console circular e, em
  ensaio separado, a divisão de 576 KiB descrita no DT06 e no DT preparado.
- [ ] Revisar a retenção, os mapeamentos e a exclusão de escritores no alvo
  antes de qualquer ensaio de escrita.

- [x] Boot completo do kernel até `/init` BusyBox em QEMU ARM64 virt com
  Image trim4 e initramfs originais; console ramoops virtual recuperado.
  Variante separada registra falha DT-role. Não comprova boot ou USB no Quest.
  `docs/reports/2026-12-16-trim4-qemu.md`.

- [x] Definir contrato e critérios de aceitação/rejeição do eventual helper leaf
  direto (ABI/CFI/SCS/BTI/PAC/ranges), sem helper implementado ou aprovado.
- [x] Implementar subconjunto read-only de ELF/BTI/registradores/PAC/ranges e
  fixtures negativas; 68 grupos, resultado global só PENDING/REJECT.
- [x] Revisar/endurecer limites do parser e auditar vínculo local de callers/
  imports: 72 CRCs consistentes, dependência qcom-scm explícita; não prova build/ABI.
- [x] Implementar checagens reutilizáveis de conteúdo/versões/provedor/namespace/
  dependências e política explícita, com negativos; 69 grupos, sem aprovação runtime.
- [x] Especificar pacote de evidências e plano de build offline isolado (B0–B5),
  com diretórios novos e proteções preservadas; nenhum helper/build executado.
- [ ] Revisar proposta de fontes/caller inerte, retenção Full LTO e contexto de
  linha/retorno antes de implementar/construir candidato isolado; sem loader/Quest.
  Revisão textual: `docs/reports/2026-11-23-cache-leaf-b0-source-review.md`.
  Leitor sanitizado público encontrado; B0 segue PENDING por ABI/geometria,
  retenção não comprovada, erratas e contexto.
  Revisão adicional: `docs/reports/2026-11-23-cache-leaf-b0-hotplug-abi-review.md`.
  Draft separado: `docs/reports/2026-11-23-cache-leaf-explicit-geometry-abi-draft.md`.
  Três argumentos propostos; passo S não prova envelope de efeitos G. Não adotado.
  Revisão: `docs/reports/2026-11-25-cache-leaf-preshutdown-envelope-review.md`.
  APIs públicas de hotplug confirmadas; contexto/ordem de locks e G/operação
  seguem pendentes, sem candidato/build.
- [x] Separar passo S e envelope G em modelo aritmético host independente:
  4.185 casos enumerados e 2.000 aleatórios; 70 grupos, sem prova de G real.
- [x] Revisar fontes públicas de geometria: cacheinfo pode estar incompleto,
  getter per-CPU não exportado e listas liberadas no hotplug; DT histórico sem
  propriedades line/block-size. Não demonstram G; B0 permanece pendente.
- [x] Conferir contrato oficial DMA Linux 5.10: bordas de página e garantia de
  dma_get_cache_alignment, implementação local constante; não valida leaf manual.
  Páginas Arm retornaram 403; efeitos arquiteturais/contexto continuam pendentes.
- [x] Revisar dispatcher DMA: coerência, IOVA, SWIOTLB e dependência vendor
  impedem tratar sync_single como flush universal. Substituição genérica recusada;
  próximo modelo host: bordas por página separadas do passo, sem prova física.
- [x] Modelar envelope por páginas em perfil host separado: 525 casos enumerados
  e 2.000 aleatórios, suíte com 71 grupos; extensão inteira/passo/envelope distintos,
  sem medir página/cache ou aprovar contrato operacional.
- [x] Ligar config/página aos seis recursos e PoC claims da timeline host:
  4 KiB de página vs 64 KiB de streaming, 72 grupos; trace completo 4 KiB-buffer
  continua fora do limite. PA numérico não comprova VA/mapping/aliases.
- [x] Especificar M01–M10 para mapping/aliases: domínio VA/PA/DMA, faixa inteira,
  atributos, permissões, aliases e lifetime/contexto distintos de conversão;
  nenhuma propriedade real aprovada ou API de mapping invocada.
- [x] Modelar projeção VA/PA host do envelope inteiro, segmentos e conflitos
  declarados de aliases: 2.000 pedidos sintéticos, 73 grupos; mapping/PTEs/
  canonicalidade/inventário exaustivo/lifetime continuam não verificados.
- [x] Ligar views estáticas dos seis recursos a escritas/PoC da timeline host:
  colisões VA inter-recurso e writer não RW recusados, 74 grupos; snapshot_id
  coerente não comprova continuidade real entre fases.
- [x] Especificar invalidação temporal da evidência: mudanças de tradução,
  atributos/aliases/recurso/contexto e efeito incerto impedem reutilização;
  shutdown exige ponte de contexto, sem presumir PTEs destruídas ou criar retomada.
- [x] Modelar estados temporais de revisão no host: stale/context/frozen,
  sem restore/rebaseline, 2.000 casos de interseção; 75 grupos. Timeline
  consistente não prova observação completa nem mapping contínuo real.
- [x] Compor revisão temporal com a mesma timeline: cenário estático completo
  é recusado no uso pós-fronteiras sem ponte de contexto. 76 grupos; não prova
  mappings destruídos ou impossibilidade de boot, nem permite claims de ponte.
- [x] Especificar CB01–CB10 da ponte escrita/shutdown/manutenção: kexec fonte
  sustenta janela VA antes de MMU-off, mas config stock o desabilita; loader
  legado tem reescrita opcional pós-shutdown e não é a timeline host validada.
- [x] Revisar LV01–LV08 até último VA: core/init do módulo, stack/SCS/task,
  providers/dados e tabelas ativas distintos dos recursos de transição;
  refcount/símbolo não provam lifetime real ou closure de dependências.
- [x] Modelar conjuntos retidos/publicados separados e closure de dependências
  declaradas, com seis vínculos de recursos, ciclos/init/roles faltantes recusados;
  77 grupos, sem refs reais, contabilização de memória ou prova de inventário.
- [x] Modelar usos/fases e invalidação transitiva do grafo: 169 pares
  vítima/consumidor, 78 grupos; marcador de último uso não autoriza release
  nem fecha a ponte de contexto pós-shutdown.
- [x] Ligar requisitos de dependências aos índices de staging, final-clean e
  entrada descrita, sem inferir último uso: 79 grupos; lifetime declarado
  coerente não sobrepõe REJECT independente por contexto pós-fronteiras.
- [x] Consolidar L01–L14, M01–M10, CB01–CB10 e LV01–LV08 por evidência
  documental/host, candidato offline futuro e recursos reais; sem novo modelo.
  Matriz: `docs/reports/2026-11-27-evidence-gate-consolidation.md`.
- [x] Consolidar pauta documental B0 de ABI/geometria/operação/caller e comparar
  macro privado com contrato zero: sem equivalência presumida, operação escolhida
  ou ABI nova. `docs/reports/2026-11-27-b0-design-decision-packet.md`.
- [x] Obter tópicos oficiais Arm versionados CTR/CVAC/CIVAC/DSB pelo serviço
  público: CWG tem limite normativo de efeitos e fallback zero de 2 KiB.
  Sem G do Quest aprovado; falta relação com agregação sanitizada/envelope.
  `docs/reports/2026-11-27-arm-cache-normative-review.md`.
- [x] Conferir CWG sanitizado: higher-or-zero preserva o limite de tamanho para
  encodings válidos já incorporados; fallback local zero→128 não equivale ao
  limite arquitetural conservador. Envelope alinhado/contexto continuam pendentes.
  `docs/reports/2026-11-27-cwg-sanitised-upper-bound-review.md`.
- [ ] Validar identidade, capacidade/impacto e lifetime do CMA padrão e adquirir/
  reter destinos reais Image/initrd/DT, com pares de liberação e handles originais.
  Revisão de alternativas stock: buddy/alloc_pages_exact limitados a 4 MiB;
  alloc_contig_pages não exportado. ACR exportado exige wrapper de seleção/
  lifetime novo e revisado, ainda PENDING. Nenhuma concessão nova ou chamada no
  Quest. `docs/reports/2026-12-04-allocator-route-validation.md`.
  Alternativa experimental implementada offline: sete concessões buddy próprias
  de 4 MiB, aceitas somente se a união retornada for contígua. Core C testado
  com UBSan/5.040 permutações e compilado ARM64 protegido em O/M novos; sem
  módulo/runner, teste no Quest ou adoção automática de outra política.
  `docs/reports/2026-12-04-buddy-imagefit-core.md`.
  Wrapper/runner separados agora preparados: q3_buddy_trial.ko protegido,
  20 imports stock conferidos, registro ownership 144 bytes em .bss, testes
  reais C/UBSan e ADB fake/ELF. Uma transação até sete blocos de 4 MiB,
  release imediato, sem payload. Nenhum comando Quest ou concessão; consentimento
  específico pendente. `docs/reports/2026-12-08-buddy-imagefit-trial-preparation.md`.
  Ensaio 01 depois autorizado: preflight parou no DT divergente, outro boot.
  Seis completions conhecidos; zero transferência/inserção/alocação ou comando
  posterior. Guard consumido, sem retry/reanchor. Novo hash não localizado em
  26 DTBs locais examinados; comparação de captura atual é próximo gate.
  `docs/reports/2026-12-08-buddy-imagefit-preflight-dtb-mismatch.md`.
  Capturas DT 02/03 depois interrompidas no transporte: prefixos de 81.920/
  389.120 bytes, sem frame; 03 registrou status 255 e foi restart explicitamente
  pedido pelo usuário, sem retry automático. Nenhum módulo/alocação. Coletor
  16 KiB/base64 preparado/testado offline (102 grupos), não executado no Quest.
  `docs/reports/2026-12-08-dtb-transfer-interrupted.md`.
  Captura 04 concluída: 43 blocos/698.964 bytes, hash integral e 47 completions
  conhecidos; diferenças DT confinadas a `reg`/unit-address RPC, restante
  RAM/CMA/reservas/consumidores idêntico. Runner 02 fixa somente o novo SHA
  bruto, com módulo/política original; proveniência repetida e 103 grupos host
  aprovados. Na preparação, guard 02 ainda não consumido e ensaio não executado.
  `docs/reports/2026-12-08-buddy-intent02-dtb-review.md`.
  Ensaio buddy 02 depois autorizado e concluído: sete blocos de 4 MiB
  concedidos **não adjacentes**, devolvidos pelos handles próprios. Report
  `ENOSPC`, fase recusada/zero handles retidos/self-reference; unload normal,
  ausência do módulo e cleanup temporário próprios confirmados, 22 conclusões
  conhecidas. Guard 02 consumido; sem destino Image ou retry.
  `docs/reports/2026-12-08-buddy-intent02-result.md`.
  Revisão ACR offline: isolamento 4 MiB (pedido 28 MiB pode isolar 32 MiB
  se início for somente 2 MiB-alinhado). Getter de metadata exportado não
  substitui get/put_online_mems ausentes da tabela stock; snapshot MOVABLE
  não fecha a admissão/undo do migratetype. Gates A01–A05 documentados;
  sem seleção PFN, módulo/runner novo, retry ou comando no Quest.
  Perfil/exports/fontes e envelope testados offline; 104 grupos aprovados,
  zero falhas/ignorados. ACR continua PENDING antes de código operacional.
  `docs/reports/2026-12-14-contig-range-admission-review.md`.
  A01/A02: notificadores não delimitam todas as mudanças; ZONE_MOVABLE vazia
  nas duas capturas históricas e totais inconclusivos para adjacência.
  `docs/reports/2026-12-15-contig-range-history.md`.
  Verificação somente leitura de heaps interrompida em `su` (127, sem frame).
  Guard consumido, sem comandos posteriores. Revisão do DT anterior: oito
  CMA dedicados e um carveout seguro; heap de sistema sem garantia física.
  Após reconexão, leitura 02 confirmou root, release e config, parando no DT
  divergente de outro boot. Seis conclusões conhecidas, sem listar heaps.
  `docs/reports/2026-12-16-heap-interface-review.md`.
  Captura 05 completa e inventário 03 concluído: 12 nomes, sete dos oito
  CMA dedicados observados; nenhuma concessão para Image.
  `docs/reports/2026-12-16-heap-inventory-result.md`.
  Identidade e par curto de 2 MiB observados no intento 03; capacidade para Image
  e retenção de destinos de payload continuam pendentes.
- [x] Reutilizar inventário histórico e comparar com baseline ADB autorizado:
  kernel/compatibles e 271 nomes de módulos iguais; config/DT completo/mapas já
  disponíveis. Contadores CMA globais não provam disponibilidade do pool.
  `docs/reports/2026-11-27-existing-captures-and-adb-baseline.md`.
- [x] Preparar ensaio CMA separado de 2 MiB/512 páginas, align=9, uma chamada
  externa e release imediato; sem payload/buddy/cache/salto. Sem prazo duro
  prometido; retenção em falha e runner real exigem implementação/revisão.
  `docs/reports/2026-11-27-cma-small-allocation-experiment-plan.md`.
- [x] Implementar fonte separado do ensaio 2 MiB e testar corpos C com mocks/
  UBSan: 80 grupos. Release recusado conserva handles core/self-reference;
  sem build ARM64, runner real, transferência/carga ou aquisição no Quest.
  `docs/reports/2026-11-27-cma-small-allocation-source-host.md`.
- [x] Construir módulo ARM64 de ensaio 2 MiB em O=/M= novos; 29 imports com CRCs
  stock conferidos, proteções e storage core inspecionados; 81 grupos. Preparação
  original preservada (2.336 arquivos). Sem transferência/carga/aquisição real.
  `docs/reports/2026-11-27-cma-small-allocation-arm64-build.md`.
- [x] Implementar runner one-shot separado e testar parser/transferência/
  completion/freeze com ADB fake: 82 grupos. Preflight real autorizado parou
  na lista ADB vazia; zero comandos root, transferências ou inserções.
  `docs/reports/2026-11-30-cma-small-runner-preflight.md`.
- [x] Conexão e root confirmados em novo preflight; kernel/config conferem.
  DT atual diverge e não foi localizado em 18 DTBs locais; zero transferências/
  cargas. Intentos anteriores mantidos sem replay/cleanup.
  `docs/reports/2026-11-30-cma-small-preflight-dtb-mismatch.md`.
- [x] Capturar DT atual (698.964 bytes, mesmo boot), comparar todos os nós e
  localizar diferença apenas nos capids TX/RX/nome do nó RM; RAM/CMA idênticos
  no DT. Fixar novo hash exato no runner, sem normalização/relaxamento.
  `docs/reports/2026-11-30-dtb-anchor-comparison.md`.
- [x] Ensaio real 2 MiB em novo intento 03 concluído: identidade CMA, aquisição/
  release true, sem held/pinned residual, unload e cleanup confirmados; 22 passos
  conhecidos. Sem payload/cache/shutdown/salto.
  `docs/reports/2026-11-30-cma-small-live-result.md`.
- [x] Preparar/testar/inspecionar artefato separado de 8.000 páginas, align=9,
  mediante autorização específica, e executar um intento: **NULL**, nenhuma faixa
  adquirida; unload e cleanup confirmados, sem retry. Não identifica causa interna.
  `docs/reports/2026-11-30-cma-imagefit-result.md`.
- [x] Modelar geometria: 8.000 páginas em pool de 8.192 com align=512 permitem
  apenas o início do pool; 768 KiB de cauda não garantem flexibilidade ou capacidade.
- [x] Preparar trim4 offline com delta exato -O2→-Os, sem cortes de subsistemas/
  proteções; verificador/negativos e payload DT/initramfs rechecados localmente.
  `docs/reports/2026-11-30-usb-trim4-preparation.md`.
- [x] Concluir e medir trim4 separado: 26,75 MiB, redução de 4,5 MiB; verificador
  estrito aprovado, pedido arredondado 28 MiB. Capacidade não inferida do tamanho.
  `docs/reports/2026-11-30-usb-trim4-result.md`.
- [x] Preparar artefato próprio e executar intento único autorizado de 28 MiB:
  identidade CMA true, NULL, sem handles/self-pin; unload e cleanup confirmados.
  `docs/reports/2026-11-30-cma-trim4fit-result.md`.
- [x] Definir diagnóstico de capacidade/causa do NULL antes de mais pedidos
  arbitrários. Stock capturado tem CMA_SYSFS/DEBUG_FS/CMA_DEBUG desabilitados;
  nenhuma interface de bitmap ou telemetria no alvo foi presumida/ativada.
  Revisão local: três ensaios no mesmo boot/config/DT; NORETRY também seleciona
  MIGRATE_ASYNC. Bitmap sem janela versus falha de isolamento/migração não
  distinguíveis com os relatórios atuais. Hipótese de tracepoints públicos
  requer revisão própria; nenhum observer ou novo ensaio implementado/executado.
  `docs/reports/2026-11-30-cma-null-cause-review.md`.
  Intento instrumentado 05 agora capturou sequência completa sem busy/falhas ACR;
  revisão de todos os retornos na fonte identifica recusa na busca de janela
  do bitmap, antes de ACR. Inferência dependente da fonte, sem titular ou prova
  retrospectiva das recusas antigas. Não é leitura de bitmap bruto.
  `docs/reports/2026-12-04-cma-diagnostic-bitmap-result.md`.
- [x] Revisar APIs públicas de tracepoint, assinaturas, CFI/contexto e SRCU/RCU;
  classificador/lifetime host separados recusam causas inventadas e detach
  incompleto. 91 grupos, sem observador implementado ou diagnóstico novo no Quest.
  `docs/reports/2026-11-30-cma-trace-diagnostic-review.md`.
- [x] Implementar/testar corpos C e falhas parciais, construir módulo diagnóstico
  stock separado, verificar 35 imports/proteções/callbacks core e runner estendido.
  94 grupos, sem diagnóstico runtime novo.
- [x] Executar ensaio instrumentado em conexão pronta: primeiro preflight
  autorizado parou em **ADB offline**, zero root/transferência/carga/alocação.
  Intento encerrado e guard preservado; exige reconexão e novo intento revisado.
  `docs/reports/2026-11-30-cma-diagnostic-offline-preflight.md`.
  Após reconexão, intento 02 passou enumeração e parou em **root-id timeout,
  completion desconhecido**; nenhuma chamada ADB posterior ou transferência/
  carga. Intervenção no headset necessária; não fazer polling/retry/cleanup.
  `docs/reports/2026-11-30-cma-diagnostic-root-timeout.md`.
  Intento 03 solicitado expressamente repetiu timeout em root-id; também
  encerrado/congelado, zero transferência/carga/alocação. Sem retry automático.
  Intento 04 passou root/kernel/config; **novo boot, DT com hash divergente**.
  Parou antes de transferência/carga; busca em 21 DTBs locais sem correspondência.
  Necessária captura limitada/comparação sob escopo próprio, sem relaxar hash.
  `docs/reports/2026-11-30-cma-diagnostic-new-boot-dtb.md`.
  Captura 02 autorizada concluída (698.964 bytes, boot igual nos checkpoints);
  31 bytes divergentes só em capids/reg e unit-address RM, RAM/CMA/outros 4.365
  nós iguais. Hash do runner ainda não alterado; nenhuma carga sob escopo de captura.
  `docs/reports/2026-11-30-dtb-second-boot-comparison.md`.
  Consentimento posterior: hash bruto exato novo fixado só no runner diagnóstico;
  intento 05 concluído, três eventos válidos/NULL, callbacks removidos/drenados,
  unload e cleanup confirmados. Nenhum destino retido, sem nova tentativa.
- [ ] Identificar titular/distribuição das reservas CMA ou outra rota segura de
  aquisição, antes de alterar consumidores, tamanho ou política de migração.
  Mapa fonte/DT: oito heaps CMA Qualcomm são dedicados, nenhum ligado ao default;
  backend DMA/IOMMU tem link explícito, pool atômico fonte 256 KiB. Pools DMA
  genéricos e buffers minidump são candidatos, consumo atual não medido.
  Coleta proposta somente de vínculos sysfs exige escopo próprio.
  `docs/reports/2026-12-04-default-cma-consumers-review.md`.
  Coleta de vínculos 01 autorizada parou em boot-before: boot atual difere do
  diagnóstico 05. Nenhum vínculo lido ou comando posterior; nova observação
  precisa ser explicitamente limitada ao boot atual, sem retroatribuição.
  `docs/reports/2026-12-04-consumer-bindings-boot-change.md`.
  Coleta 02 sob novo escopo concluiu no boot atual: um device vinculado a cada
  driver, 430 bytes, boot igual nos checkpoints; sem módulo/alocação/escrita.
  Perfil kernel/config/DT atual e reservas físicas não foram medidos nessa coleta.
  `docs/reports/2026-12-04-consumer-bindings-current-result.md`.
  Confirmação de perfil 01 autorizada: mesmo boot dos vínculos, release/config
  coincidem; hash bruto DT limitado diverge. Nenhuma âncora alterada ou comando
  posterior. DT atual precisa de comparação privada antes de confirmar wiring.
  `docs/reports/2026-12-04-consumer-profile-current-result.md`.
  Captura DT atual autorizada concluiu: 698.964 bytes, mesmo boot; diferença
  restrita a capids RPC/nome (31 bytes), RAM/CMA e wiring idênticos. Novo DT USB2
  privado gerado offline, BusyBox/initramfs revalidados em cópia/QEMU user;
  suíte 96/0/0 reexecutada. Nenhuma âncora alterada ou boot/handoff tentado.
  `docs/reports/2026-12-04-current-dtb-and-busybox-readiness.md`.
- [ ] Implementar e validar staging, zero-fill, integridade/readback, mappings,
  exclusão de writers/DMA e publicação até PoC após a última escrita.
- [ ] Integrar alocações retornadas ao loader e validar entrada ARM64 compatível
  com as proteções; se escolhida a hipótese direta, criar transição sem cópia.
- [ ] Fechar shutdown de CPUs/dispositivos, DMA/SMMU, watchdog e QMP/RPMh,
  limites de abort, transporte/supervisão, âncora independente e logs recuperáveis.
- [ ] Validar progressivamente no Quest e demonstrar BusyBox/initramfs, USB ECM,
  IP/shell e recuperação de falhas no kernel novo.

**Próximo gate offline:** revisar proposta de fontes/caller inerte e retenção
Full LTO antes de implementar/construir candidato; lifetime real segue pendente.
Criar fontes, preprocessar, executar Kbuild/dry-run ou compilar/linkar candidato
exige escopo separado e revisado; esta consolidação não autoriza essas ações.
Qualquer operação no aparelho exige nova autorização específica; autorizações
consumidas não podem ser reutilizadas.
Nenhum item pendente acima foi autorizado ou executado por esta atualização.

## Fontes, build e proteções

- [x] Identificar kernel do aparelho: `5.10.246-gd7102a837402`, ARM64.
- [x] Preparar fonte pública e Clang Android 14.0.7 r450784e.
- [x] Construir kernel/módulos com CFI estrito, SCS, Full LTO e MODVERSIONS.
- [x] Comparar 15.919 CRCs exportados com o Module.symvers fornecido.
- [x] Resolver geração BTF com pahole adaptado para a ambiguidade CFI.
- [x] Preservar `x18` e LR no frame de 96 bytes do retorno ARM64.
- [x] Bloquear caminhos de símbolos privados incompatíveis com CFI.
- [ ] Implementar handoff completo usando interfaces compatíveis com CFI.
- [ ] Demonstrar equivalência completa ao kernel binário do fabricante;
  o hash interno do aparelho não é o commit público disponível.

## SCM e plataforma

- [x] Substituir ABI SCM legado por chamadas exportadas `qcom_scm_*`.
- [x] Obter endereços/formatos do DT e validar o esquema de seis CPUs.
- [x] Manter escrita core-hang bloqueada no esquema legado do Quest real.
- [x] Tratar falhas e restauração de USB, watchdog e GPU nos caminhos previstos.
- [x] Testar falhas parciais, referências e propagação de erros em host.
- [x] Executar preflight RO independente no aparelho; inserir/remover passou.
- [ ] Validar preparação completa de todos os dispositivos para o salto.
- [ ] Estabelecer contrato de DMA/SMMU, RPMh/AOP, GPU e periféricos.
- [ ] Validar watchdog de aplicação/seguro no fluxo completo; o comando seguro
  de desativação não oferece uma operação inversa equivalente.

## Primeiro alvo em RAM

- [x] BusyBox 1.36.1 estático ARM64, fontes/config e licenças preservadas.
- [x] Initramfs CPIO verificável; `/init` sem montagens de discos.
- [x] Fluxo USB ECM: alvo `10.42.0.2/24`, host `10.42.0.1/24`.
- [x] Preparar teste isolado de console PL011 e ECM com `dummy_hcd` e dois
  namespaces de rede. [Procedimento](quest3/virt-ecm/README.md).
- [x] Capturar pelo PL011 virtual o pânico da VM 01 antes de `/init`.
  Validar separadamente o transporte serial de blocos sintéticos até 1 MiB.
- [x] Confirmar na VM 03 o boot BusyBox, o ECM virtual em high-speed e a
  transferência de 15.113 bytes de log com SHA-256 conferido no host.
- [x] Conferir na VM as vistas RW/RO das 6.237 páginas sintéticas e detectar
  três caudas incorretas mesmo com transporte ECM íntegro.
- [x] Comparar MTE off/on na VM: HWCAP2, `mprotect`, flags de seis VMAs e
  hashes das três áreas confirmados nos logs recebidos pelo ECM emulado.
- [x] Observar quatro execuções A/B/A/B após atualização do mesmo inode
  tmpfs entre CPUs virtuais. Sem comprovação de publicação física.
- [x] Confirmar 18 hashes de seis leitores em QEMU e detectar a perda de
  oito linhas do printk antes do transporte. Comparar as declarações de
  CPU, ramoops e DMA no DT06 e no modelo preparado.
- [x] Conferir metadados do Quest sem root: seis CPUs, topologia de cache,
  memória, IOMMU, UDC, watchdog e pstore. [Registro](docs/reports/2026-12-17-readonly-overview.md).
- [x] Comparar 182 referências DT06/modelo e a reserva CMA padrão de 32 MiB.
  Disponibilidade contígua e atividade de DMA permanecem indeterminadas.
- [x] Revisar a cobertura inicial de watchdog e USB do trim5 e reunir os
  resultados das seis frentes. [Relatório](docs/reports/2026-12-17-trim5-peripherals.md).
- [x] Confirmar o vínculo `dwc3`/`platform` do UDC no Android sem root.
  Identidade do watchdog, estado e velocidades USB continuam indeterminados.
- [x] Distinguir registro genérico e Qualcomm; observar em dois boots QEMU
  do trim5 uma entrada virtual mesmo sem os três módulos Qualcomm.
- [x] Compilar os três módulos de watchdog para trim5 em cópia isolada e
  conferir 99 registros de versão/fornecedor. Sem carregamento no aparelho.
- [x] Conferir empacotamento e leitura dos arquivos do núcleo Qualcomm e
  Gunyah em dois boots virtuais, sem teste de ativação dos drivers.
- [x] Verificar tamanho exato, SHA-256 bruto e páginas preenchidas do arquivo
  de diagnóstico na VM ECM; rejeitar truncamento de um byte zero.
- [x] Verificar vínculo histórico Gunyah no Android e índice `depmod` do
  trim5 com controle negativo de núcleo ausente. Estado atual não medido.
- [x] Validar `modinfo` e `lsmod` no BusyBox de diagnóstico em dois boots
  QEMU e reproduzir o pacote de 775.010 bytes. Carregamento não testado.
- [x] Conferir o perfil de 190 páginas com seis leitores e rejeitar troca
  pelo perfil anterior. Verificar `simple-bus` e GICv3 declarados para Gunyah.
- [x] Medir avanço dos seis leitores durante a janela de tráfego ECM virtual
  de 64 KiB. A exclusão de DMA físico continua pendente.
- [x] Comparar os vínculos cliente–controlador–IOMMU e as reservas com
  vários consumidores no DT06 e no modelo preparado.
- [x] Conferir a origem de `dma-coherent` nos dois DTs e a seleção padrão
  do dispositivo DMA pelo DWC3. Coerência física não medida.
- [x] Kernel candidato com 33 provedores/imports relevantes embutidos.
- [x] DTB USB2 peripheral/high-speed: sete alterações semânticas permitidas.
- [x] Preservar ambos os PHYs e as reservas de memória.
- [x] Evitar roundtrip textual do dtc antigo que alterava uma propriedade.
- [x] Validar janela `[0x90000000,0x93400000)` no iomem capturado.
- [x] Corrigir entrada pelo `text_offset`: offset zero entra em `0x90000000`.
- [x] Ajustar `/chosen/linux,initrd-start/end` em cópia do DTB.
- [x] Preparar bootargs de diagnóstico com `rdinit=/init`.
- [ ] Reservar/assegurar destino contra alocação e DMA do kernel antigo;
  ausência de sobreposição no iomem não significa posse da RAM.
- [ ] Iniciar Image/initramfs/DTB no Quest.
- [ ] Validar enumeração USB, IP, shell e funcionamento dos drivers no alvo.

## CPUs e reinício

- [x] Teste individual CPU1: desligamento e restauração, máscara final `0-5`.
- [x] Modelar múltiplos CPUs e rollback com falhas simuladas.
- [ ] Resolver concorrência e desligamento de todos os CPUs secundários.
- [x] Confirmar EFI runtime/reset indisponível no teste do aparelho.
- [x] Compilar observadores tipados de reboot/syscore/restart, sem uso ativo.
- [x] Ler modo atual: COLD (`0`), panic não especificado (`-1`).
- [x] Validar em hardware ciclo COLD → WARM → COLD sem reiniciar.
- [x] Solicitar um reinício com política WARM armada e receber ack do ADB.
- [ ] Comprovar qual handler/rota de firmware concluiu esse reset.

## Logs persistentes — bloqueio atual

- [x] Analisar console/PMSG, init e crash reporter.
- [x] Comprovar no binário uma rota de descarte/purge de logs sem panic.
- [x] Verificar logcatd; sua configuração não prova execução e não contém
  a combinação explícita `logcat -L -c` nas regras recebidas.
- [x] Procurar descritores pstore abertos: nenhum encontrado na captura.
- [x] Identificar que os FDs de console na saúde são do modo charger.
- [x] Capturar RAM ramoops por módulo RO validado no aparelho e SHA256.
- [x] Testar marcador PMSG com preenchimento e referência verificada.
- [x] Confirmar ausência do marcador e cauda zerada após teste COLD.
- [x] Criar referência nova e solicitar teste WARM.
- [x] Registrar que o Singularity causou reinícios completos adicionais antes
  da coleta; root só voltou na quinta tentativa.
- [ ] Isolar retenção WARM: o último resultado é **inconclusivo** por esses
  reinícios intermediários; não prova falha nem sucesso exclusivo do WARM.
- [ ] Obter captura anterior às tentativas de root ou transporte externo.
- [x] Preparar a consulta após desconexão e mudança confirmada de boot.
  `quest3/pstore-capture/next_boot.py` validado com transporte simulado.
- [x] Executar no Quest sem root aos 9,47 s do novo boot. Pstore montado,
  console não confirmado; precedência aos consumidores não demonstrada.
- [x] Verificar o caminho do console no mesmo boot aos 117,94 s: arquivo
  não encontrado. Horários de início de adbd e panicreporter indeterminados.
- [x] Separar consulta ao caminho, abertura e listagem no protocolo 02.
  Testes locais com remoção simulada e três consoles QEMU.
- [x] Conferir no mesmo boot do Quest a classificação de `stat` e `ls` e
  a transferência sintética. Leitura real de um console presente pendente.
- [x] Auditar timeout local da tentativa 02 e confirmar mudança de boot por
  consulta separada. A coleta antecipada 02 não chegou a iniciar.
- [x] Preparar protocolo 03 com esperas separadas e conferir atraso simulado
  de 138 s, timeouts, referência desatualizada e reconexão no mesmo boot.
- [x] Auditar a tentativa 04: consulta no novo boot aos 9,80 s, caminho
  não encontrado e listagem negada. Retenção física continua inconclusiva.
- [x] Preparar e testar no host a leitura única do console anterior via shell,
  com transporte simulado. `quest3/pstore-capture/early_console.py`.
- [x] Executar a consulta sem root no Quest após boot completo: resposta
  confirmada, console não confirmado, sem transferência de conteúdo.
- [x] Confirmar montagem e listagem do pstore pelo shell sem root no boot
  corrente. Leitura de registros anteriores ainda não confirmada.
- [ ] Validar registro dos callbacks finais antes de ensaios de transição.

## Publicação e continuidade

- [x] Registrar sessão de 2026-11-16 em relatório revisado, sem novos logs privados.
- [x] Revalidar snapshot RO no aparelho, hashes, boot consistente e cleanup.
- [x] Executar 23 verificações host sem falhas ou testes ignorados nesta sessão.
- [x] Autorizar e validar marcador PMSG no mesmo boot, sem reset (2026-11-16).
- [x] Automatizar análise offline da linha do tempo; suíte atual com 24 aprovações.
- [x] Revisar HOW_TO_PORT do Quest Pro e revalidar DT/layout com a captura atual.
- [x] Auditar dependências mailbox AOP/QMP e disponibilidade no initramfs mínimo Quest 3.
- [x] Compilar candidato separado com provedores AOP/QMP embutidos (Image e 236 módulos).
- [ ] Validar handshake e estado herdado Anorak em hardware, após os pré-requisitos de captura/handoff.
- [x] Preparar fontes/toolchain fixadas, pahole e configuração QMP separada.
- [x] Testar corpo real qmp_open em host, com sucessos e falhas simuladas.
- [x] Revisar normalização da config e preparar verificador de artefatos QMP; 25 testes host aprovados.
- [x] Aplicar verificador ao novo Image completo e registrar hashes/layout.
- [x] Preparar DT diagnóstico QMP, revisar política RAM-first dos bootargs e revalidar layout.
- [x] Reproduzir inventário das 18 referências privadas e cruzar exports stock/contextos de restart.
- [x] Capturar metadados RO da janela RAM e revisar assinatura vendor de alloc_contig_range.
- [x] Identificar migratetype dos 13 pageblocks em uma amostra sincronizada: 11 MOVABLE, 2 UNMOVABLE.
- [ ] Demonstrar posse de um destino elegível, sem confundir com segurança DMA.
- [x] Preparar protótipo RO com testes host e recusa de hotplug sem proteção de lifetime.
- [ ] Demonstrar proteção de lifetime compatível com APIs stock antes de carga da sonda pageblock.
- [x] Preparar alternativa stop_machine desarmada, compilar com config/CRCs stock fornecidos e auditar imports.
- [x] Autorizar e avaliar uma amostra stop_machine no aparelho, com coleta e remoção confirmadas.
- [x] Calcular geometria: trechos MOVABLE de 12/8/24 MiB não comportam Image de 43,125 MiB.
- [ ] Definir estratégia adquirível de posicionamento antes de generalizar o layout do loader.
- [x] Medir baseline e preparar redução usb-trim1 sem perder provedores explícitos/hardening conferido.
- [x] Concluir build usb-trim1 e verificar artefatos/geometria: 39,125 MiB, redução insuficiente para 24 MiB.
- [x] Revisar cortes incrementais de rede/filesystems e preparar perfil usb-trim2 separado.
- [x] Concluir build usb-trim2 e verificar Image: 35,9375 MiB, ainda acima de 24 MiB; sem posse demonstrada.
- [x] Planejar geometria fora da janela fixa com DT/iomem históricos: nove intervalos, sem escolher base ou adquirir páginas; 33 testes host aprovados.
- [x] Preparar coletor RO de DT/iomem/zonas com boot antes/depois, hashes e testes ADB simulados; suíte com 34 aprovações, sem captura nova no Quest.
- [x] Reconectar Quest ao ADB e obter capturas novas correspondentes, somente leitura: dez leituras aprovadas com hashes/boot conferidos, sem módulos/pausa de CPUs.
- [x] Localizar os 13 descritores dinâmicos no boot da coleta, com consulta única autorizada; 396 MiB identificados, sem prova de RAM disponível.
- [x] Inventariar os 13 pedidos CMA, consumidores e restrições; auditar interfaces/logs no mesmo boot e confirmar export tipado de consulta, sem carga de módulo.
- [x] Autorizar/preparar consulta única dos 13 descritores: módulo com vinte CRCs stock, proteções e testes; suíte com 36 aprovações.
- [x] Restabelecer ADB no mesmo boot e confirmar ausência do temporário da falha de envio, que teve zero inserções.
- [x] Executar a única consulta autorizada (uma inserção) e confirmar remoção de módulo/sysfs/temporário, com checagem posterior e CPUs inalterados.
- [x] Revisar lifetime/exports e caminho vendor de remoção de subseções; adicionar modelo host de concorrência (37 testes), sem nova operação no aparelho.
- [ ] Demonstrar contrato de lifetime para a janela exata incluindo caminhos vendor antes de ampliar sondagem; leitor CPU/notifier/iomem não bastam.
- [x] Rastrear origem RM/SGL, capability supplier, pareamento e conflitos BUSY do mem_buf; testar corpos C revisados com mocks (38 testes host), sem nova operação no Quest.
- [ ] Estabelecer importações ativas/procedência contínua da janela exata; captura System RAM e localização dos pools CMA não provam imunidade a remoção.
- [x] Revisar removable/DMA-BUF sysfs e cobertura de seções: 60 cruzadas, 56 integrais e quatro com buracos no snapshot; nenhuma prova de imunidade, 39 testes host aprovados.
- [x] Comparar rotas de aquisição stock: exports CMA/buddy, limites e alocações separadas; modelo de posse/rollback e 41 testes host, sem chamar alocadores no Quest.
- [x] Produzir candidato dentro do teto nominal de 32 MiB: trim3 verificado com image_size de 31,25 MiB e proteções/requisitos preservados; pedido arredondado ainda ocupa todos os 32 MiB, sem prova de disponibilidade.
- [x] Concluir build Image trim3 separado, arquivar artefatos/hashes e medir redução de 4,6875 MiB desde trim2; 41 testes host aprovados, sem boot ou alocação.
- [x] Validar layout host de três blocos retornados de fixtures: Image/CMA padrão, initrd/DT buddy, bounds/slots/janela ARM64/DT e chosen-only rewrite; 61 grupos aprovados, sem aquisição, base real escolhida ou alteração do loader.
- [ ] Revisar validador C e integração desarmada de faixas retornadas com staging, descritores e exclusão de fontes/scratch; geometria host não comprova posse/lifetime ou autoriza alocação/handoff.
- [x] Implementar núcleo C aritmético separado e consulta de interseção com os três slots completos; UBSan, saídas preservadas em erro e 2.000 casos diferenciais, com 62 grupos host aprovados, sem incluir o header no loader.
- [ ] Revisar representação/lifetime e aliases de fontes/descritores/código/page tables/scratch e plano de staging; máscara sem interseção não comprova aquisição ou validade de páginas.
- [x] Modelar recursos de staging/snapshots e descritores 255-entry apenas no host, com aliases/zero-fill/chain corruption e 63 grupos aprovados; retenção de metadados não comprova handles vivos, sem integração/handoff.
- [x] Comparar offline relocação (~68,63 MiB) versus direto hipotético (~36,02 MiB, buffer 4 KiB); 64 grupos aprovados, mesma Image CMA 32 MiB, sem posse/escrita/handoff ou pico medido.
- [x] Detalhar contrato documental de handles/mappings/lifetime, streaming/cache e falhas da hipótese direta; distinguir readback de clean até PoC, sem implementação/aprovação runtime ou novo grupo de testes.
- [x] Modelar traços host das fases/falhas do contrato direto, recusando escrita antecipada, selagem incompleta, mutação após clean e comandos após incerteza; 65 grupos aprovados, sem writer/integração ou prova de recursos reais.
- [x] Confrontar offline contrato direto com fontes/ABI stock e mapping/cache: pares CMA/buddy disponíveis, PoC helpers sem export e flush_dcache_page apenas flag; sem adaptador/build/operação no Quest, permanecem 65 grupos.
- [x] Revisar offline opções de cache e fronteiras do fluxo: observação/freezer/USB, watchdog seguro sem inversa e shutdown global distintos; rollback legado não comprovado, 65 grupos e nenhum helper/adapter aprovado.
- [x] Modelar cobertura por ranges/última escrita no host: bytes/linhas dirty, PoC/I-cache e fronteiras independentes, com oráculo seeded e 66 grupos; sem helper/assembly/writer/loader ou admissão runtime.
- [x] Compor vínculo host de layout, fases e cobertura sob recursos/ranges exatos: writes de payload derivados, seal/final-clean coerentes e 67 grupos; trim3 sintético com buffer 64 KiB, sem admissão runtime (4 KiB completo excede o limite desta composição).
- [x] Revisar offline evidências necessárias de lifetime/ABI/CFI: lookup sem pin, risco de lock order e três calls diretos em leaf histórico com BTI/x18 preservado; nenhuma claim promovida, sem build/port live, 67 grupos.
- [x] Definir contrato leaf v1 e critérios L01–L14, com PAC explícito em todos os retornos, separação ABI/cache/lifetime e vetores/controles negativos especificados; sem helper/verificador novo, 67 grupos.
- [x] Implementar verificador estático read-only parcial do contrato leaf: parser ELF bounded, BTI/registradores/PAC CFG e ranges uint64, com controles negativos e 68 grupos; sem aprovação global, helper ou execução de bytes.
- [x] Endurecer limites de nomes/queries do parser e auditar hashes/callers/imports do ELF histórico: 72 versões/CRCs compatíveis e dependência qcom-scm observada; 68 grupos, proveniência/ABI completa permanecem PENDING.
- [x] Automatizar checks host de conteúdo/versões/CRCs/providers/namespaces/dependências e política explícita, com negativos e substituição coerente ainda PENDING; 69 grupos, sem prova de build/CFI/lifetime ou autorização.
- [x] Especificar pacote completo e plano B0–B5 de build offline isolado, sem criar candidato ou pastas de build, rodar Kbuild ou integrar loader; permanecem 69 grupos.
- [ ] Revisar proposta de fontes/caller inerte, retenção sob Full LTO e contexto de linhas/PAC/retorno antes de implementar/construir candidato; sem autorizar carga ou execução.
- [ ] Validar contrato direto com handles/ABI/plataforma reais e revisar transição sem cópia antes de qualquer implementação/ativação runtime; exige escopo e autorização novos no aparelho.
- [ ] Validar identidade do pool padrão, lifetime/ABI e autorização de eventual experimento de aquisição/liberação; não usar pools dedicados nem habilitar handoff.
- [x] Revisar plano de consulta de identidade CMA sem aquisição, separado do teste de alocação; modelo fake de ordem/cleanup/uso único, 42 testes host aprovados, sem execução no Quest.
- [x] Implementar fonte da consulta de identidade e controlador desarmado sem transporte real; testes de corpos C e falhas simuladas, 44 testes host aprovados, sem módulo ARM64 construído ou carga no Quest.
- [x] Construir consulta de identidade contra stock no host e verificar imports/CRCs/proteções: .ko ARM64 de 280.784 bytes, 23 versões/CRCs conferidos no ELF, 45 testes host aprovados; controlador continua desarmado.
- [x] Revisar transporte/recuperação: corrigir cleanup prematuro após timeout, exigir fence por comando e bloquear após incerteza/interrupção/falha de journal; guards remotos, 46 testes host aprovados, sem dispositivo.
- [ ] Revisar/implementar recibo remoto de conclusão, quiescência, lease/isolamento de caminhos e adaptador ADB/su antes de qualquer habilitação live ou nova autorização específica; sem aquisição implícita.
- [x] Implementar referência host de recibos/lease persistentes: publicação exclusiva/fsync, pinagem, barreira de claim após crash e fd herdável; 47 testes aprovados, sem dispatcher ou integração live.
- [ ] Implementar/revisar supervisor Android e wait/reap, raiz/lease canônicas e validação de filesystem/SELinux antes de integrar recibos/observação ao controlador; receipt recuperado não autoriza cleanup.
- [x] Preparar núcleo supervisor C com default desarmado e fixtures host: wait/reap, streams bounded, recibo antes da resposta, lease herdada/sinais/falhas; 48 testes aprovados, sem build Android ou operação no Quest.
- [ ] Concluir gate Android/Bionic além do build desarmado já verificado: ABI/runtime, dispatcher, bootstrap/catálogo nativos e schema v2 antes de qualquer integração live.
- [x] Baixar NDK r30 oficial com autorização, verificar tamanho/SHA-1/CRCs e registrar SHA-256; preparar em .work sem instalação global, 48 testes host reconferidos e sem operação no Quest.
- [x] Construir main ARM64/Bionic API28 desarmado e variante de linkcheck do núcleo: ELF/imports/versões/PIE/NX/RELRO/NOW e flags conferidos, 49 testes host aprovados; sem execução Android ou alteração de proteções kernel.
- [ ] Revisar dispatcher stock, bootstrap/catálogo v2, observação de recuperação e ABI/runtime antes de integrar o helper; build desarmado não autoriza envio, cleanup ou alocação.
- [x] Revisar bootstrap/catálogo v2 e implementar observação explícita no host: pins/boot/lease, recibos de fixtures C e rejeição de inconsistências; 50 testes aprovados, sem admissão/migração/replay/cleanup ou dispositivo.
- [ ] Revisar envelope de sequência/predecessor/ações tipadas e implementar bootstrap/writer nativos; recibos v2 sem ordem não autorizam transações ou retomada.
- [x] Modelar rascunho v3 não executável com papéis/argumentos tipados, links por receipt/outcome, checkpoints locais e vetores sintéticos; 51 testes host aprovados, incluindo reescrita de cauda não ancorada sem alegação de autenticidade.
- [ ] Revisar protocolo de produção/bootstrapping nativo e claim-before-effect sob lease, sem tratar hash de autorização ou modelo v3 como permissão de executar.
- [x] Implementar referência nativa de bootstrap somente de metadados, padrão desarmado, com raiz exclusiva/pai ancorado e observador sem importação; 52 grupos host aprovados, incluindo falhas, substituições, concorrência e resposta perdida.
- [ ] Validar build Android separado do bootstrap e revisar pai/boot/autorização reais, ACK/importação duráveis e ativação; referência host não concede admissão ou operação no Quest.
- [x] Compilar bootstrap separado ARM64/Bionic API28 em variantes mínima/núcleo retido, ambas desarmadas; verificar ELF/flags/IR/imports/main offline e preservar evidências, com 53 grupos host aprovados, sem execução Android.
- [ ] Modelar ACK local durável/importação explícita de pins sob contexto e journal fixados, sem ativação implícita ou retomada após falha incerta.
- [x] Implementar referência host de intent/ACK/importação explícita somente de pins de fixtures, checkpoint no mesmo writer vivo e observação sem recuperação após falha/reinício; 54 grupos aprovados, sem admissão real.
- [ ] Revisar completion/contexto reais e âncora independente de reconciliação do ACK; integrar importação de produção somente após gate explícito, sem ativar writer pela leitura de bytes completos.
- [x] Modelar completion com framing nonce/status existente, reply/receipt exatos, contexto wait/streams/boot fornecido e comparação por checkpoint externo anterior; 55 grupos host aprovados, sem autenticação, publisher externo ou retomada.
- [ ] Escolher/revisar mecanismo independente de âncora e origem confiável das observações antes de implementar publisher/reconciliação operacional; outro arquivo autodeclarado não resolve ACK incerto.
- [x] Registrar escolha do usuário por witness separado e testar referência local SQLite FULL/Ed25519: vínculo único por base, chave anterior, publicação vs observação, falhas/SIGKILL e reopen read-only; 56 grupos aprovados, sem deployment/admissão.
- [ ] Revisar isolamento, autenticação/política do cliente e proteção contra rollback/não-equivocação do witness; duas bases com a mesma chave ainda podem assinar histórias conflitantes.
- [x] Implementar auditoria read-only com âncora de binding anterior e evidência portátil de dois bindings assinados conflitantes; 57 grupos aprovados, com limites de forks ocultos/âncora autoselecionada e sem votos por duplicatas, prevenção ou retomada.
- [x] Testar wrapper host de política do cliente: chaves distintas, scope exato publish/observe, mensagens assinadas e nonce reclamado antes da delegação; 58 grupos aprovados, sem serviço autenticado de produção, origem de política ou anti-replay durável.
- [x] Registrar escolha do usuário por log + monitor independente e testar modelo bounded de heads Merkle, âncora anterior e varredura completa de bindings; 59 grupos aprovados, sem persistência/deployment ou garantia contra baseline antigo.
- [ ] Especificar armazenamento/recuperação da âncora atual do monitor e domínio independente de confiança; assinatura com chave distinta não impede rollback de seu estado.
- [x] Implementar store host one-lifetime com intenção durável antes da assinatura, predecessor único, CAS de head e inspeção read-only sem recuperação; 60 grupos aprovados e teste adicional no filesystem do projeto, sem alegar resistência a rollback conjunto de banco/âncora.
- [ ] Definir autoridade/armazenamento independente da âncora mais recente e recuperação operacional, impedindo bypass do store/assinador; SQLite e pins locais não fecham esse gate.
- [x] Organizar fontes atuais, revisões, scripts, relatórios e diagnósticos.
- [x] Documentar resultados negativos/inconclusivos e bloqueios reais.
- [x] Preservar pacotes entregues e checksums; inventariar exclusões de build.
- [ ] Validar handoff, recuperação e primeiro boot antes de qualquer release
  operacional. A publicação de pesquisa não encerra essas pendências.
