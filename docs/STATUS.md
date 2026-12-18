# Estado consolidado

**18/12 — controlador BAM:** os 31 canais sem grupo visível correspondem
ao BAM configurado para controle remoto. O DT descreve duas regiões
adjacentes de 4 KiB para BAM e SLIMbus. O contador `in_use` mede clientes
e não comprova transferências em curso. [Análise](reports/2026-12-17-readonly-overview.md).

**18/12 — membros IOMMU:** 47 membros em 45 grupos, com todos os vínculos
de retorno conferidos. DWC3 sozinho no seu grupo; 67 canais associados a
três controladores, um sem vínculo de grupo visível.
[Coleta e limites](reports/2026-12-17-readonly-overview.md).

**18/12 — revisão QSMMU:** política `atomic` do DWC3 compatível com o
domínio padrão `DMA` observado. Os 55 clientes diretos no DT não permitem
inferir a composição dos 45 grupos físicos.
[Análise](reports/2026-12-17-readonly-overview.md).

**18/12 — coleta privilegiada concluída:** 45 domínios padrão legíveis
(36 `DMA`, 5 `identity`, 4 `unmanaged`), USB `DMA` e driver Gunyah
habilitado. [Resultados e limites](reports/2026-12-17-readonly-overview.md).

**18/12 — preparação offline:** coletor de domínios padrão e indicador
Gunyah testado em 29 cenários sintéticos, com shell ADB privilegiado
direto ou `su -c` existente, sem troca automática entre os modos.
[Escopo](../quest3/device-tools/README.md).

**18/12 — Quest:** consulta ADB sem root confirmou `gh-watchdog` no
dispositivo Gunyah e `dwc3` no UDC. Atividade do temporizador e retenção
de logs continuam sem comprovação. [Coleta](reports/2026-12-17-readonly-overview.md).

**18/12 — terminal:** falha do alocador PTY do BusyBox original reproduzida
no trim5. A variante Unix98 passou em dois boots com seis CPUs virtuais e
PSCI via SMC. Pacote de 142 páginas separado, ainda sem ensaio físico.
[Relatório](reports/2026-12-18-trim5-smp-pty.md).

**18/12 — coerência DMA:** o DWC3 declara `dma-coherent` nos dois DTs e
o caminho padrão seleciona o próprio dispositivo. Publicação da Image
continua pendente. [Revisão](reports/2026-12-17-readonly-overview.md).

**18/12 — DMA:** 14 das 16 referências habilitadas chegam a controladores
que declaram o mesmo provedor IOMMU que o USB. Mapeamentos ativos e tráfego
físico continuam desconhecidos. [Análise](reports/2026-12-17-readonly-overview.md).

**18/12 — ECM virtual:** os seis leitores avançaram na leitura da Image
sintética na janela de uma transferência de 64 KiB verificada pelo receptor.
Os 18 hashes passaram. [Método e limites](../quest3/virt-ecm/README.md).

**18/12 — perfil de inspeção:** 190 páginas verificadas em QEMU com seis
leitores e 18 hashes. Comparados barramento e controlador de interrupção
do watchdog Gunyah nos dois DTs. [Ensaio](../quest3/virt-ecm/README.md)
e [limites físicos](reports/2026-12-17-trim5-peripherals.md).

**BusyBox de inspeção:** `modinfo` e `lsmod` validados em dois boots trim5
no QEMU com arquivos de diagnóstico. Nenhum driver Qualcomm carregado.
[Resultado e limites](reports/2026-12-17-trim5-peripherals.md).

**18/12 — watchdog:** vínculo Android com `gh-watchdog` confirmado em
arquivo de 16/11. No trim5, `depmod` confirmou a dependência do núcleo
Qualcomm. A atividade atual do temporizador permanece desconhecida.
[Revisão](reports/2026-12-17-trim5-peripherals.md).

**Layout do diagnóstico:** teste com seis leitores em QEMU confirmou o
arquivo compactado de 785.433 bytes e o preenchimento de 999 bytes. Controle
de truncamento validado. [Limites e dependências](reports/2026-12-17-trim5-peripherals.md).

**Trim5 em QEMU:** pacote de diagnóstico com dois arquivos de watchdog
como dados, 192 páginas compactadas e quatro hashes confirmados em dois
boots. Sem carregamento de módulos. [Ensaio](reports/2026-12-17-trim5-peripherals.md).

**Watchdog trim5:** três módulos compilados isoladamente, 99 registros de
versão conferidos. O DT06 e o modelo têm um nó Gunyah e nenhum do modelo
SoC. A auditoria estática não mede atividade no Quest.
[Auditoria estática](reports/2026-12-17-trim5-peripherals.md).

**Controle trim5 em QEMU:** uma entrada virtual de watchdog em dois boots
sem os módulos Qualcomm. A contagem no Android não identifica o supervisor.
Console anterior de 13.198 bytes verificado na VM.
[Análise](reports/2026-12-17-trim5-peripherals.md).

**Consulta de periféricos no Quest:** UDC associado a `dwc3` no barramento
`platform`. Leitura do estado e velocidades negada. Watchdog não identificado.
[Resultado](reports/2026-12-17-trim5-peripherals.md).

**Watchdog e USB físico:** o driver Gunyah está configurado como módulo
e ausente do conjunto inicial examinado. Conferidas 19 referências USB.
[Evidências e seis pendências físicas](reports/2026-12-17-trim5-peripherals.md).

**Dependências DT06:** 182 referências resolvidas coincidem com o modelo
preparado. CMA padrão declarada de 32 MiB, distinta do total de 396 MiB.
[Contagens e limites](reports/2026-12-17-readonly-overview.md).

**Quest 3 — 17/12, sem root:** seis CPUs online nas duas leituras, L3
compartilhado, 45 entradas IOMMU visíveis e CmaFree de 1.548 KiB.
Pstore montado, registros esperados não encontrados. [Consulta e limites](reports/2026-12-17-readonly-overview.md).

**Seis CPUs virtuais:** 18 hashes confirmados via ECM depois de separar
o relatório dos leitores do `printk`. Inventário estático do DT06 comparado
com o modelo preparado. [Resultados](../quest3/virt-ecm/README.md).
Continuam pendentes no Quest a recuperação persistente de logs, publicação
de cache, atributos reais dos mapeamentos, exclusão de DMA e coordenação
final das CPUs secundárias.

**Execução entre CPUs virtuais:** quatro atualizações de um mesmo arquivo
em tmpfs produziram as quatro respostas esperadas na CPU oposta. Validado
o comportamento do `exec` em QEMU; publicação física permanece pendente.
[Ensaio](../quest3/virt-ecm/README.md).

**Atributos ARM64 em QEMU:** o suporte MTE anunciado, `mprotect` e as flags
das seis VMAs coincidiram nos modos off/on; os hashes dos dados foram iguais.
[Resultados e limites](../quest3/virt-ecm/README.md).

**Memória sintética em QEMU:** 6.237 páginas conferidas por duas vistas
compartilhadas e três hashes recebidos via ECM virtual. O controle negativo
detectou um byte residual no fim de cada área. [Teste e limites](../quest3/virt-ecm/README.md).

**QEMU ECM 03 aprovado:** BusyBox iniciou, `cdc_ether` enumerou em high-speed
e o log de 15.113 bytes atravessou o ECM virtual entre namespaces. O host
verificou a cópia recebida pela serial. O USB físico e a recuperação de logs
no Quest continuam pendentes. [Resultado](../quest3/virt-ecm/README.md).

**QEMU ECM 01:** o console PL011 capturou um pânico antes de `/init`
durante a inicialização do controlador simulado. Preparado perfil virtual
02 sem o driver específico MSM e com verificação no host do arquivo recebido.
A ligação do kernel 02 falhou por símbolos duplicados entre dois PHY físicos.
O perfil virtual 03 exclui esses dois PHY.
[Experimento](../quest3/virt-ecm/README.md).

**Tentativa 04 concluída:** aos 9,80 s do novo boot, `stat` não encontrou
o console e a listagem do pstore foi negada ao shell. Nenhum log recuperado.
[Cronologia e limites](../quest3/pstore-capture/EARLY-CONSOLE.md).

**Coletor 03 preparado no host:** esperas separadas de 300 s e 180 s para
desconexão e reconexão, com validação de boot. A seleção do dispositivo
falhou na tentativa 03, antes do shell.
[Protocolo](../quest3/pstore-capture/EARLY-CONSOLE.md).

**Tentativa 02:** a espera por desconexão expirou antes da coleta. A consulta
separada confirmou um novo boot aos 52,24 s de atividade. Sem leitura do
console. [Cronologia](../quest3/pstore-capture/EARLY-CONSOLE.md).

**Console 02 — verificação parcial no Quest:** no mesmo boot, `stat` não
encontrou o console e `ls` recebeu permissão negada. Transferência sintética
confirmada, sem leitura do console ou reinicialização.
[Limites dos testes](../quest3/pstore-capture/EARLY-CONSOLE.md).

**Mesmo boot, 117,94 s:** `stat` não encontrou o console; listagem
indisponível. Não foi possível obter os horários de início dos serviços
pelo shell. [Cronologia](../quest3/pstore-capture/EARLY-CONSOLE.md).

**Quest 3 — consulta sem root aos 9,47 s do novo boot:** mudança de boot
e montagem do pstore confirmadas. Console não confirmado; retenção física
inconclusiva. [Resultado](../quest3/pstore-capture/EARLY-CONSOLE.md).

**Coletor sem root executado no Quest:** consulta confirmada após o boot
completo, sem registro de console confirmado. Leitura antecipada e retenção
continuam pendentes. [Resultado](../quest3/pstore-capture/EARLY-CONSOLE.md).

**Quest 3 — pstore sem root:** montagem e listagem confirmadas no boot atual.
O acesso aos registros anteriores e a coleta antes dos consumidores ainda
não foram comprovados. [Resultado](reports/2026-12-16-pstore-shell-access.md).

**Pstore em QEMU:** com as dimensões do DT06, o console começou a 192 KiB
do início da reserva virtual. O BusyBox recuperou 13.128 bytes no segundo
boot. Em outro teste, recuperou a cauda de 4.084 bytes após a volta do anel.
Ambos os hashes coincidiram. [Detalhes](../quest3/usb-trim/README.md).

**Recuperação de logs no QEMU:** o BusyBox do segundo boot leu pelo pstore
o console anterior (13.131 bytes, SHA-256 confirmado). A RAM foi mantida
pelo host. Recuperação no Quest continua pendente.
[Procedimento e controles](../quest3/usb-trim/README.md).

**Trim5 em QEMU system:** duas inicializações com o mesmo initramfs
de diagnóstico confirmaram a concordância entre o log do kernel e MTE
anunciado ao processo. DminLine e CWG ficaram em 64 bytes nos dois casos.
[Comparação das VMs](../quest3/usb-trim/README.md#trim5--comparação-de-mte-em-duas-vms).

**Quest 3 — cache em espaço de usuário:** DminLine e CWG de 64 bytes,
MTE não anunciado ao processo. Execução única sem root e limpeza confirmada.
[Resultados e limites](reports/2026-12-16-trim5-cache-el0.md).

**Trim5 — mapeamento linear:** o teste de compilação confirmou os atributos
previstos pelos headers ARM64 e detectou o índice incorreto no controle
negativo. O tipo efetivo depende também do estado de MTE/MAIR.
[Resultados e limites](reports/2026-12-16-trim5-map-contract.md).

**Trim5 — limites de cache no host.** Com passo hipotético de 64 bytes,
arredondar só os arquivos ao passo omite 1.609.664 bytes da área preparada.
As extensões completas cabem sob seis hipóteses de linhas alinhadas.
[Análise e limites](reports/2026-12-16-trim5-cache-bounds.md). PoC pendente.

**Quest 3 — retenção temporária confirmada:** ambas as comparações SHA-256
passaram com pausa de 102,75 ms. DminLine sanitizado de 64 bytes nas duas
amostras. Destinos zerados e devolvidos, módulo removido. Sem publicação de
cache ou handoff. [Resultado](../quest3/trim5-retain-trial/README.md).

**Retenção temporária preparada em host.** Duas comparações SHA-256 e
amostras informativas da geometria de cache. A publicação até PoC e a
retenção durante a transição seguem pendentes. [Escopo e limites](../quest3/trim5-retain-trial/README.md).

**Quest 3 — staging real confirmado.** A Image trim5, o initramfs e o
DT ajustado passaram na releitura SHA-256. As 6.237 páginas foram zeradas
e verificadas, os blocos devolvidos e o módulo removido. Sem handoff.
[Resultado e limites](../quest3/trim5-stage-trial/README.md).

**Ensaio de staging preparado:** o módulo privado incorpora os três arquivos,
com 38 símbolos versionados conferidos. Cópia, SHA-256 e zeragem testados
em memória local antes do ensaio acima. [Detalhes](../quest3/trim5-stage-trial/README.md).

**Quest 3 — padrão sintético confirmado:** escrita, comparação, zeragem
e releitura dos zeros em 6.237 páginas. Três blocos devolvidos e módulo
removido. Carregamento dos arquivos reais ainda pendente.
[Resultado](../quest3/trim5-pattern-trial/README.md).

**Ensaio de escrita sintética preparado:** 117 grupos host aprovados e 36
símbolos versionados conferidos. A inspeção de metadados anterior passou
no Quest; o resultado posterior da escrita está acima.
[Escopo](../quest3/trim5-pattern-trial/README.md).

**16/12 — Quest 3: inspeção de metadados concluída.** 7.168 páginas dos
28 MiB passaram nas verificações; três blocos devolvidos, módulo removido
e limpeza confirmada. Permissões de escrita, exclusão de DMA e carregamento
real ainda pendentes. [Resultado](../quest3/trim5-map-trial/README.md).

**16/12 — Verificação em páginas:** 6.237 páginas conferidas no host com
fontes seladas. Ensaio de metadados para as 7.168 páginas alocadas preparado,
sem operação no Quest. [Verificação](../quest3/trim5-stream/README.md) e
[escopo do módulo](../quest3/trim5-map-trial/README.md).

**16/12 — Cópia e releitura locais:** 25.546.752 bytes verificados com os
três arquivos reais e concessões simuladas. Nenhuma escrita no Quest.
[Resultados e requisitos para o alvo](../quest3/trim5-staging/README.md).

**16/12 — Coexistência confirmada no Quest:** o ensaio 03 obteve
24 + 2 + 2 MiB, validou a geometria e devolveu os três blocos. 22 etapas
confirmadas. Sem payload ou destino retido. [Registro](../quest3/trim5-joint-fit/README.md).

**16/12 — Ensaio conjunto 01 interrompido na transferência.** Nove etapas
confirmadas; `upload-once` terminou com `unknown-transport`, sem saída ou
confirmação remota. Nenhum comando de inserção enviado. O diretório temporário
foi criado; o estado do arquivo é desconhecido. Guard consumido. Operações
no Quest suspensas, inclusive leituras e limpeza. Evidência local:
`private-diagnostics/trim5-joint-live-01/`.

**16/12 — Ensaio conjunto preparado:** 24+2+2 MiB, 32 versões conferidas,
112 grupos host aprovados. Coexistência no aparelho ainda pendente.
[Escopo](../quest3/trim5-joint-fit/README.md).

**16/12 — Quest 3: concessão de 24 MiB confirmada.** A faixa contígua e
alinhada comportou a geometria do trim5 e foi devolvida imediatamente.
Módulo removido e temporários limpos. Próximo passo: retenção conjunta dos
destinos. [Resultado no aparelho](reports/2026-12-16-trim5fit-result.md).

**16/12 — Ensaio de 24 MiB preparado offline:** 109 grupos host aprovados.
Módulo stock separado e runner vinculado ao DT 05. Sem operação no aparelho
na preparação; o resultado posterior está acima.
[Escopo e validação](../quest3/cma-trim5fit/README.md).

**16/12 — Trim5 validado em QEMU:** tamanho efetivo de 23,125 MiB, pedido
de 24 MiB. Boot até BusyBox com initramfs original e de diagnóstico. Capacidade
física verificada posteriormente em ensaio separado. 106 grupos host aprovados nessa etapa.
[Resultado e limites](reports/2026-12-16-trim5-sizing.md).

**16/12 — Boot ARM64 virtual confirmado:** Image trim4 e initramfs originais
chegaram ao BusyBox em QEMU. A variante de diagnóstico registrou a recusa
esperada por falta do DWC3 do Quest no DT virtual. O boot no Quest e o ECM
continuam pendentes. [Evidência de sistema](reports/2026-12-16-trim4-qemu.md).

## Conclusão

**Atualização de 2026-12-16:** ADB visível, consulta de heaps interrompida
com status 127 em `su`, sem frame. Após reconexão, a leitura 02 confirmou
root/config/release mas parou em outro boot com DT divergente. O DT anterior
e as fontes não mostram um heap independente aprovado para a Image.
[Verificação de DMA heaps](reports/2026-12-16-heap-interface-review.md).

Captura 05 e consulta 03 concluídas no novo boot. Dos 12 nomes observados,
nenhum demonstrou uma rota para 28 MiB físicos contíguos de uso geral.
[Inventário verificado](reports/2026-12-16-heap-inventory-result.md).

Última suíte (15/12): 105 grupos host aprovados, zero falhas/ignorados.
Notificadores não cobrem toda a mudança de zona. Nas duas capturas históricas,
ZONE_MOVABLE estava vazia; os totais das demais zonas não decidem adjacência.
[Verificação offline A01/A02](reports/2026-12-15-contig-range-history.md).
B0 PENDING; progresso ~40% subjetivo (35–45%), não prontidão ou prazo de boot.
Consolidação de L01–L14, M01–M10, CB01–CB10 e LV01–LV08 distingue evidência
documental/host, candidato offline futuro e recursos/execução reais.
No cenário completo: contexto REJECT, lifetime declarado PENDING, global REJECT.
Isso não prova mappings destruídos ou boot impossível. Ensaio real curto de
2 MiB CMA adquirido/devolvido passou; sem destinos de payload retidos, staging
operacional, publicação física de cache ou boot alternativo demonstrado.
Ensaio posterior separado de 31,25 MiB retornou NULL; unload e cleanup confirmados.
Trim4 offline reduziu Image para 26,75 MiB (pedido arredondado 28 MiB), sem
cortes adicionais além da otimização -O2→-Os. Ensaio autorizado de 28 MiB
posteriormente executado: NULL, sem posse residual; unload e cleanup confirmados.
Não há capacidade suficiente para Image demonstrada.
O intento diagnóstico 05 posteriormente capturou recusa antes de ACR: a sequência
completa mais a revisão dos retornos na fonte identifica busca sem janela livre
no bitmap para 28 MiB/align=9. Titular e causas dos intentos do boot antigo seguem
desconhecidos; é inferência fonte-específica, não leitura do bitmap ou prova
integral de equivalência binária stock.

Criar fontes/build de candidato requer escopo separado e revisado; qualquer
operação no Quest requer nova autorização específica. Controlador desarmado,
loader preservado, sem commit/push posterior à publicação inicial.
[Matriz de evidências e gates](reports/2026-11-27-evidence-gate-consolidation.md).

Revisão offline após buddy 02: ACR exige envelope de isolamento de 4 MiB;
28 MiB começando em offset 2 MiB afetariam envelope de 32 MiB. As APIs stock
de read-lock do hotplug não estão exportadas, e observar MOVABLE não fecha a
transição para isolamento/undo. Cinco gates explícitos antes de um novo caller;
sem seleção de PFNs, implementação de allocator/runner ou comandos no Quest.
Verificador offline novo, fontes/config/exports vinculados e 104 grupos host
aprovados; isso não testa concorrência real ou aquisição no aparelho.
[Revisão ACR de lifetime/admissão](reports/2026-12-14-contig-range-admission-review.md).

Pacote documental B0 explicita decisões pendentes de interface, semântica,
envelope, janela e retenção. Leitura do macro privado confirma primeira DC sem
teste prévio de comprimento zero; não é implementação equivalente ao contrato
zero do leaf, nem alegação de bug do kernel. Operação/ABI não selecionadas,
B0 PENDING e 79 grupos mantidos, sem novo modelo/candidato/build/Quest/push.
[Pauta de decisão B0](reports/2026-11-27-b0-design-decision-packet.md).

Texto oficial Arm CTR/CVAC/CIVAC/DSB obtido pelo serviço público, versão
2026-09, sem credenciais/JavaScript. Supera parcialmente a limitação histórica
de acesso: CWG documenta máximo de efeitos de clean/invalidate e fallback zero
de 2 KiB. Isso não valida G/S do Quest nem o envelope alinhado; falta confrontar
agregação sanitizada e aplicabilidade de contexto/features/erratas. B0 PENDING,
sem nova ABI/operação/modelo/candidato/build/Quest/push; 79 grupos mantidos.
[Revisão normativa Arm e protocolo Linux](reports/2026-11-27-arm-cache-normative-review.md).

Revisão local CWG: FTR_HIGHER_OR_ZERO_SAFE conserva o máximo do limite de
tamanho para entradas válidas incorporadas, tratando zero como maior.
Essa conclusão condicional não valida encodings reservados, estabilidade ou
envelope alinhado G. Fallback local CWG zero→ARCH_DMA_MINALIGN=128 é caminho
distinto, não prova genérica de G. Sem patch/modelo/ABI/candidato/build/Quest
ou push; B0 PENDING e 79 grupos mantidos.
[CWG sanitizado e limite superior](reports/2026-11-27-cwg-sanitised-upper-bound-review.md).

Coleta básica ADB especificamente autorizada e concluída, sem elevação de
privilégios, scripts enviados, escrita solicitada, módulos ou aquisição de RAM.
Comparação posterior confirma kernel/compatibles e 271 nomes de módulos iguais
às capturas anteriores; DT completo/config/iomem/zoneinfo já existem para revisão
offline. Sessão atual shell, iomem mascarado; CmaFree global 528 KiB não prova
disponibilidade de pool nem impossibilidade de alocar após migração/reclaim.
Sem novas consultas após pedido de priorizar arquivos existentes. Próximo marco
funcional a preparar é ensaio delimitado de aquisição/liberação, não autorizado
por essa coleta. Sem alteração de código/modelo/candidato/build/commit/push.
[Capturas existentes e baseline atual](reports/2026-11-27-existing-captures-and-adb-baseline.md).

Preparado plano concreto de ensaio CMA pequeno: 2 MiB/512 páginas, alinhamento
ordem 9, uma chamada externa ao allocator e release imediato, sem payload ou
handoff. Revisão confirma retries internos mesmo com NORETRY e ausência de
prazo duro; falha de release exige estado core retido e bloqueio de unload,
não cleanup cego. Próxima unidade proposta é fonte separada/testes host, com
build e execução em escopos posteriores. Sem nova ADB/código/build/modelo/push.
[Plano do ensaio CMA pequeno](reports/2026-11-27-cma-small-allocation-experiment-plan.md).

Fonte separado do ensaio CMA pequeno implementado em `quest3/cma-small-allocation/`,
mediante autorização para fonte/testes host: pedido fixo 2 MiB, uma chamada externa,
release imediato, estado core/self-reference em falha e relatório imutável.
Corpos C efetivos compilados contra mocks com UBSan; suíte 80 grupos, sem
falhas/skips. Sem build ARM64/Kbuild, aquisição real, ADB, carga ou push.
Próximo incremento proposto: revisão/build stock offline em escopo próprio,
sem autorização implícita para implantação.
[Implementação e regressões do ensaio](reports/2026-11-27-cma-small-allocation-source-host.md).

Build ARM64 isolado do ensaio 2 MiB concluído (290.808 bytes), sem warnings;
29 imports/CRCs stock conferidos. Inspeção ligada ao ELF confirma call sites
únicos CMA/refcount, handles core, ramo de release false sem unpin, marcadores
PAC/SCS e BTI nos landing pads CFI. Verificador e negativos novos; 81 grupos.
2.336 arquivos da preparação original preservados, sem mudança no diff tracked
do kernel. Sem ADB, transferência/carga ou RAM adquirida. Próxima etapa no
aparelho exige consentimento específico e runner revisado; controlador continua
desarmado. B0 do leaf PENDING; sem commit/push.
[Build e inspeção ARM64 do ensaio](reports/2026-11-27-cma-small-allocation-arm64-build.md).

Runner separado do ensaio 2 MiB implementado e testado com ADB fake: parser,
âncoras, transferência exata, inserção única, cleanup condicionado e freeze
após qualquer erro. O preflight real autorizado parou na enumeração ADB vazia:
zero comandos root, transferências, cargas ou alocações. Intento/guard anteriores
mantidos sem replay e sem novas consultas após a parada. É necessário reconectar
e autorizar o Quest para revisar novo intento. Suíte 82 grupos, zero falhas/skips;
sem alteração do .ko, reset, flash, handoff ou push.
[Runner e preflight sem dispositivo](reports/2026-11-30-cma-small-runner-preflight.md).

Segundo preflight, em intento novo após confirmação de continuidade: aparelho
acessível, root existente confirmado, release/config stock correspondem.
DT raw atual tem hash divergente; runner parou antes de mkdir/transferência/
insmod, sem comandos posteriores. Busca em 18 DTBs locais não encontrou o hash.
Próximo dado necessário é captura limitada do DT para comparação, não nova
coleta genérica/config ou relaxamento do guard. Zero alocações/cargas reais,
82 grupos mantidos; intentos 01/02 preservados, sem reset/rebuild/push.
[Preflight e divergência de DT](reports/2026-11-30-cma-small-preflight-dtb-mismatch.md).

DT atual capturado sob autorização read-only (698.964 bytes), boot igual nos
checkpoints. Comparação completa localiza 30 bytes diferentes só nos capids
TX/RX e unit-address do nó RPC RM; demais 4.365 nós/propriedades, RAM/CMA,
memreserve e header coincidem. Fonte gh_msgq confirma leitura de reg como capid,
não PA/tamanho; não prova estado equivalente do hipervisor/DMA. Novo hash bruto
exato fixado no runner, sem normalização; hash antigo continua recusado.
82 grupos mantidos, nenhum .ko modificado ou carregado; intentos 01/02
preservados. Captura não autorizou nova carga. Sem reset/flash/commit/push.
[Comparação do DT e nova âncora exata](reports/2026-11-30-dtb-anchor-comparison.md).

**Marco real do intento 03:** módulo stock exato carregado uma vez, identidade
default-CMA observada, 512 páginas/2 MiB adquiridas e devolvidas com release true,
held/pinned finais falsos. Unload, ausência e remoção de arquivo/diretório
confirmados; 22 passos conhecidos, mesmo boot nos checkpoints. Sem payload,
cache, shutdown ou handoff, nem novos comandos após o encerramento.
Pedido grande ainda não testado. Análise do Image confirma alternativa
page-rounded de 8.000 páginas/31,25 MiB com base 2 MiB, em vez do arredondamento
32 MiB do perfil vigente; não adotada. Ensaio maior exige escopo/artefato próprios.
82 grupos mantidos; controlador antigo desarmado; sem commit/push.
[Resultado real de aquisição/liberação](reports/2026-11-30-cma-small-live-result.md).

**Ensaio de tamanho do Image:** autorização específica, fonte/artefato/runner
separados, 8.000 páginas/31,25 MiB e align=9. Build zero/sem warnings, 29 CRCs
stock e proteções mantidos. Intento único executado: identidade CMA true,
alloc retornou NULL em 951.355 ns; acquired/held/pinned falsos, zero release calls.
Unload e cleanup confirmados, 22 passos conhecidos, sem retry ou comandos
posteriores no aparelho. Quatro novos grupos host, total 86 aprovados.
Geometria mostra único início possível no pool nominal para esse pedido;
768 KiB de cauda não permitem deslocamento de 2 MiB. Causa interna de NULL
não observada. Layout vigente inalterado; próximos estudos de redução offline,
sem nova carga, payload, shutdown, reset, flash, commit ou push.
[Resultado do ensaio de 31,25 MiB](reports/2026-11-30-cma-imagefit-result.md).

**Trim4 offline em preparação/build:** delta normalizado exato de otimização
-O2→-Os, sem cortes de recursos/proteções. Saída separada; primeira invocação
interrompida pelo timeout local de 120 s, registro fechado; continuação host com
log novo e limite adequado. Sem redução de image_size medida ainda.
Verificador estrito/negativos novos; 87 grupos aprovados. DT USB2 privado gerado
da captura atual com sete mudanças já revisadas, demais valores preservados;
initramfs/BusyBox estático e smoke QEMU userspace rechecados.
Sem operação adicional no Quest ou mudança de escopo CMA, sem commit/push.
[Preparação trim4 e limites](reports/2026-11-30-usb-trim4-preparation.md).

**Resultado trim4:** continuação do build terminou com retorno zero; verificação
estrita aprovada. image_size 28.049.408 bytes/26,75 MiB, queda de 4,5 MiB; arquivo
26.444.288 bytes. Perfil vigente pediria 28 MiB em vez de 32 MiB. Config mudou
somente a otimização, proteções/recursos mantidos. Checker corrigido para duas
flags exatas do modo CFI Kbuild já presentes em trim3; não houve remoção de CFI.
Três posições relativas em pool hipoteticamente vazio não provam capacidade.
87 grupos, sem falhas/skips; nenhum comando novo no Quest, commit ou push.
[Resultado medido trim4](reports/2026-11-30-usb-trim4-result.md).

**Intento único de 28 MiB:** artefato stock separado e 29 CRCs/proteções
conferidos, 90 grupos host. Uma inserção e uma chamada externa de 7.168 páginas,
align=9; identidade true, NULL em 300.885 ns; zero release calls, held/pinned
falsos. Unload/ausência e cleanup confirmados, 22 completions conhecidos.
Sem retry ou comandos posteriores no aparelho. Capacidade para Image não
demonstrada. Revisão local do config: CMA_SYSFS/DEBUG_FS/CMA_DEBUG desabilitados;
não assumir telemetria por esses endpoints nem repetir tamanhos às cegas.
Sem payload/cache/shutdown/handoff/commit/push.
[Resultado do ensaio de 28 MiB](reports/2026-11-30-cma-trim4fit-result.md).

**Revisão dos dois NULL:** confirmação local de mesmo boot/config/DT nos três
ensaios e código grande igual salvo nomes/tamanhos/comentários. Na fonte,
NORETRY seleciona MIGRATE_ASYNC e reduz retries de migração: NULL não mede
capacidade máxima com migração síncrona. Ocupação bitmap versus falha ACR não
distinguíveis retrospectivamente, errno interno não capturado. Três posições
de 28 MiB compartilham 24 MiB centrais. APIs públicas de tracepoint existem
no symvers, mas observador/contexto/CFI/lifetime e escopo permanecem não revistos.
Nenhum comando Quest, alteração de flags ou nova alocação; 90 grupos mantidos.
[Análise de causa e lacuna de telemetria](reports/2026-11-30-cma-null-cause-review.md).

**Preparação do diagnóstico por tracepoints:** enumeração/registro públicos,
prototypes com data e APIs SRCU/RCU conferidos no symvers/fonte. Exceção CFI já
existente do iterator não é enforcement do callback nem licença para __nocfi
novo. Contexto sem preempção proíbe trabalho bloqueante; filtro task/gate e
detach+drain são obrigações. Classificador e lifetime apenas host implementados:
contadores zero não provam bitmap cheio; falhas anteriores não impedem sucesso
posterior. 91 grupos, sem módulo/registro/alocação ou comando Quest.
[Revisão do diagnóstico e próximos gates](reports/2026-11-30-cma-trace-diagnostic-review.md).

**Diagnóstico instrumentado implementado/build stock:** q3_cma_diag, 323.232
bytes, 35 CRCs/proteções conferidos, callbacks core com filtro task/gate e
detach+SRCU/RCU. 94 grupos, incluindo C efetivo/UBSan, runner fake e negativos ELF.
Tentativa única autorizada parou na enumeração local: Quest **offline**.
Zero root, transferência, carga, registro de callback ou alocação; sem nova
chamada ADB após parada. Causa exata ainda desconhecida. Intento/guard preservados;
necessário restabelecer conexão e revisar novo intento. Sem commit/push.
[Build diagnóstico e bloqueio ADB](reports/2026-11-30-cma-diagnostic-offline-preflight.md).

**Reconexão, diagnóstico intento 02:** enumeração confirma aparelho pronto;
su -c id excedeu 15 s, completion remoto desconhecido. Fluxo congelado sem
qualquer comando ADB posterior. Zero transferência/inserção/alocação solicitadas;
boot/config/DT nem chegaram a ser consultados. Não interpretar timeout como
cancelamento/ausência de root. Journals/guards 01/02 preservados; intervenção
do usuário no headset necessária, sem polling/retry/cleanup. Causa NULL ainda
desconhecida; 94 grupos mantidos; sem commit/push.
[Parada por timeout na confirmação root](reports/2026-11-30-cma-diagnostic-root-timeout.md).

**Diagnóstico intento 03, por pedido explícito “tente novamente”:** novo
guard/journal, mesmo artefato revisado. Enumeração passou; su -c id repetiu
timeout de 15 s, completion desconhecido. Nenhuma chamada ADB posterior,
transferência/carga/alocação solicitada. Intentos 01/02 intactos, anterior
unknown não reclassificado. Necessária intervenção na etapa root; não repetir
automaticamente. 94 grupos mantidos, causa NULL ainda desconhecida.

**Diagnóstico intento 04, expressamente solicitado:** root confirmado,
kernel/config correspondentes. Boot mudou desde os ensaios CMA; FDT bruto
agora diverge da âncora exata. Seis passos conhecidos, zero mkdir/transferência/
carga/alocação solicitados; nenhum comando após parada. Busca local em 21 DTBs
sem match. Não assumir capabilities como única mudança; próxima necessidade é
captura read-only limitada com boot checkpoints, em escopo próprio.
94 grupos mantidos, runner/hash inalterados, sem commit/push.
[Novo boot e divergência de DT](reports/2026-11-30-cma-diagnostic-new-boot-dtb.md).

**Captura DT do novo boot autorizada/concluída:** 698.964 bytes, boot estável
nos checkpoints, SHA coincide com preflight 04. Comparação completa encontra
31 bytes diferentes só em reg/capids TX/RX e unit-address do nó RPC RM;
demais 4.365 nós/propriedades, RAM/CMA, header e reservas idênticos. Dtc local
aceitou ambos, 189 warnings cada (categorias iguais), não warning-free.
Somente captura/análise, sem módulo/alocação; runner mantém hash anterior
até revisão/novo escopo. Nenhum comando depois da captura; 94 grupos mantidos,
sem commit/push. Causa NULL antiga continua não observada.
[Comparação do DT do novo boot](reports/2026-11-30-dtb-second-boot-comparison.md).

**Diagnóstico real, intento 05:** novo hash DT bruto exato fixado só no runner
diagnóstico após consentimento; mesmo .ko revisado. Uma inserção/chamada de
28 MiB, NULL em 58.072 ns. Trace start/finish/info, bad=0, nenhum busy ou erro
de isolamento/migração/teste. Revisão dos retornos ACR na fonte elimina falhas
de migração para esta tupla e identifica recusa na busca do bitmap antes de ACR.
Sem atribuir consumidor, conteúdo do bitmap ou causa retrospectiva no boot antigo.
Callbacks removidos e SRCU/RCU drenados, unload/ausência e cleanup confirmados;
22 completions conhecidos. Teste do corpo C do allocator com mocks/UBSan e
contraexemplo explícito adicionado; total 95 grupos. Sem mais comandos Quest,
retry, payload, shutdown, flash, handoff, commit ou push.
[Resultado instrumentado e inferência causal](reports/2026-12-04-cma-diagnostic-bitmap-result.md).

**Mapa offline de consumidores:** oito heaps CMA Qualcomm do DT usam pools
dedicados, nenhum linux,cma; backend qcom,iommu-dma tem único vínculo explícito
ao default, com pool atômico fonte 256 KiB. Pools DMA genéricos e dois buffers
minidump de 256 KiB também podem consumir o default. Pstore-only ignora região
com retorno não negativo na fonte, portanto não prova ausência de retenção CMA.
Nenhuma dessas reservas foi medida/atribuída ao boot atual. Extração sanitizada
e negativos novos; 96 grupos, zero falhas/skips. Próxima observação proposta
é vínculo sysfs limitado de dois drivers, não alocação ou varredura ampla de fds.
Sem comandos Quest, alterações de proteções/Image ou commit/push.
[Consumidores candidatos e lacuna de observação](reports/2026-12-04-default-cma-consumers-review.md).

**Coleta de vínculos 01:** autorização read-only limitada, enumeração e boot ID
concluídos. Boot difere do ensaio diagnóstico 05; guard de correlação abortou
antes dos vínculos. Nenhum comando posterior, módulo, alocação ou escrita.
Não há confirmação runtime dos consumidores. Possível próximo escopo:
observação do boot atual com checkpoints próprios estáveis, sem atribuí-la às
reservas do boot antigo. Intento encerrado/guard preservado; 96 grupos mantidos.
[Parada na mudança de boot](reports/2026-12-04-consumer-bindings-boot-change.md).

**Vínculos atuais, coleta 02 autorizada:** 430 bytes, quatro completions
conhecidos e boot estável nos checkpoints. qcom_dma_iommu e qcom-minidump
presentes, cada um com um device vinculado. Sem módulo, alocação, escrita ou
comando posterior. Não equivale a reserva CMA medida; release/config/DT
desse boot não foram consultados. Próxima lacuna é confirmar perfil atual
antes de ligar os vínculos ao pool anteriormente revisado.
96 grupos mantidos, coleta 01 intacta, sem commit/push.
[Observação dos vínculos atuais](reports/2026-12-04-consumer-bindings-current-result.md).

**Perfil atual, confirmação 01 autorizada:** 355 bytes, quatro completions
conhecidos, mesmo boot dos vínculos 02 e checkpoints estáveis. Release e hash
config.gz coincidem; hash bruto DT limitado diverge da âncora exata revisada.
Não presumir diferença apenas em capabilities nem equivalência de wiring CMA.
Sem mudança de âncora, módulo/alocação/escrita ou comandos posteriores.
Comparação privada do DT atual é próximo escopo possível, ainda não executado.
96 grupos mantidos, sem commit/push.
[Resultado de perfil atual](reports/2026-12-04-consumer-profile-current-result.md).

**DT atual e objetivo BusyBox:** captura privada autorizada de 698.964 bytes,
mesmo boot e hash da confirmação anterior. Comparação exata local: somente
capids RPC e unit-address, 31 bytes; demais 4.365 nós, RAM/CMA, reservas e
wiring idênticos. dtc/roundtrip concordam. Novo DT USB2 privado gerado offline
com sete mudanças; BusyBox estático/initramfs revalidados em cópia e QEMU user.
96 grupos reexecutados, zero falhas/skips. Não é boot BusyBox no Quest:
destino Image 28 MiB não concedido e handoff/cache/lifetime/quiescência seguem
pendentes. Sem reancorar módulo, comandos posteriores, alocação ou shutdown.
Sem commit/push.
[DT atual, payload e bloqueios para BusyBox](reports/2026-12-04-current-dtb-and-busybox-readiness.md).

**Validação de rotas allocator stock:** pedido trim4 28 MiB exige buddy ordem
13, mas MAX_ORDER=11 só aceita até 4 MiB; alloc_pages_exact não contorna isso.
alloc_contig_pages existe na fonte, não está exportado. DMA-direct reutiliza
CMA/buddy; IOVA/VA não demonstra PA contígua. ACR exportado concede range em
retorno zero, mas wrapper de seleção não-CMA e lifetime precisam de projeto/
revisão, ainda não implementado. Nenhum novo allocator validado no Quest ou
destino adquirido. 97 grupos host aprovados, zero falhas/skips; zero comandos
Quest, alocação, desligamento ou commit/push nesta revisão.
[Limites e próximo projeto de aquisição](reports/2026-12-04-allocator-route-validation.md).

**Core allocator buddy adjacente:** implementado núcleo C experimental de
até sete concessões próprias de 4 MiB, sem retry; aceita somente união física
contígua de 28 MiB. Handles originais preservados/liberados com ordem 10;
incerteza congela/self-ref retida. Testes dos corpos C com UBSan e 5.040
permutações, perfis/erros/overflow; compile-only ARM64 com proteções em O/M
novos e 2.336 arquivos originais preservados. Não existe .ko/runner nem
concessão no Quest; política CMA não substituída. Próximo gate: wrapper de
ensaio/testes/ELF antes de qualquer deployment.
98 grupos host, zero falhas/skips; nenhum comando Quest, shutdown ou commit/push.
[Core buddy adjacente e limites](reports/2026-12-04-buddy-imagefit-core.md).

**2026-12-08 — ensaio buddy preparado, não executado:** wrapper one-shot
e runner separados, .ko ARM64 protegido com 20 imports stock conferidos e
registro de ownership 144 bytes em .bss. Somente init chama o core; report/
exit não alocam ou repetem release. Runner exige artefato/DT exatos e guarda
consumível, congela em qualquer erro/timeout/residual. 101 grupos aprovados,
zero falhas/skips, três novos (wrapper C/UBSan, fake runner, ELF negativo).
Transação proposta: até sete blocos de 4 MiB, release imediato, sem payload/
staging/handoff; aguarda consentimento específico antes de root/transfer/load.
Nenhum comando Quest, destino retido, alteração de proteções ou commit/push.
[Build, testes e escopo proposto](reports/2026-12-08-buddy-imagefit-trial-preparation.md).

**2026-12-08 — preflight buddy 01 autorizado e encerrado:** enumeração/root/
release/config passaram; DT bruto diverge, em boot diferente da captura anterior.
Seis completions conhecidos, zero transferência/inserção/alocação; nenhum
comando posterior ou checkpoint final. Guard consumido e âncora preservada.
26 DTBs locais (21 hashes) examinados sem localizar o blob atual. Não atribuir
a diferença a RPC sem comparação nem chamar o resultado de recusa do allocator.
Próximo escopo possível é captura DT read-only até 1 MiB; não executada.
101 grupos mantidos, sem módulo carregado, shutdown ou commit/push.
[Parada no DT antes da transferência](reports/2026-12-08-buddy-imagefit-preflight-dtb-mismatch.md).

**Capturas DT 02/03 interrompidas:** usuário informou reinício por bateria e
continuidade do escopo; 02 falhou no transporte. Após pedido explícito de restart
com ADB visível, 03 também falhou: status 255, prefixo 389.120/698.964 bytes,
sem frame. 02 preservou 81.920 bytes, sem status numérico. Dois completions
conhecidos por captura, nenhum comando após cada parada, módulo ou alocação.
Novo coletor de blocos 16 KiB/base64 implementado/testado **somente offline**;
kernfs exige leituras de 4 KiB, quatro por chunk. 102 grupos aprovados, zero
falhas/skips. Retomada precisa de escopo de recuperação, sem apagar o estado
inconclusivo; não houve nova âncora, reset, shutdown ou commit/push.
[Transporte interrompido e coletor preparado](reports/2026-12-08-dtb-transfer-interrupted.md).

**Captura 04 íntegra e intento buddy 02 preparado:** 698.964 bytes, 43 blocos,
47 completions e hash final/boot checkpoints coincidentes. A comparação
offline encontrou apenas a capability RPC `reg` e seu unit-address; RAM/CMA,
reservas e consumidores idênticos. Novo runner fixa o SHA bruto exato mantendo
módulo/política original. Proveniência do ELF revalidada, 103 grupos host sem
falha. Guard 02 não consumido; sem inserção, alocação ou BusyBox no Quest.
[Revisão da captura e do intento](reports/2026-12-08-buddy-intent02-dtb-review.md).

**Resultado do intento buddy 02:** sete concessões de 4 MiB ocorreram, mas
não eram adjacentes; o core devolveu seus blocos, sem handles/self-reference
retidos. Foram conhecidos 22 completions; módulo ausente e cleanup dos
temporários próprios confirmados. Guard 02 consumido; sem nova tentativa,
destino Image retido ou boot BusyBox. [Resultado do ensaio](reports/2026-12-08-buddy-intent02-result.md).

## Histórico preservado

**Atualização de 2026-11-19:** 69 grupos host aprovados, zero falhas/ignorados.
Validador offline de Image/initrd/DT em três alocações fornecidas implementado,
com bounds, protocolo ARM64, DT estático e rewrite somente de chosen. Endereços
de teste são fictícios; loader fixo preservado, nenhum alocador chamado ou boot
alternativo realizado. O usuário escolheu avançar neste layout e manter o
monitor operacional bloqueado pela âncora independente ainda não definida.
[Layout e próximos gates](reports/2026-11-18-returned-allocation-layout-host.md).

Núcleo C aritmético separado agora testado com UBSan e 2.000 casos diferenciais
seeded contra Python. Consulta por máscara considera os três destinos completos,
inclusive prefixo/padding; zero não comprova página utilizável e erros preservam
saídas. Não faz parsing de DT/header, validação de IDs/posse ou aliases entre
recursos de trabalho. Header não incluído pelo loader; sem build kernel/Android,
alocação ou operação no Quest. Próximo gate: representação/lifetime e plano de
staging/descritores antes de qualquer adaptador desarmado.
[C host e limites](reports/2026-11-18-returned-layout-c-core-host.md).

Modelo host de staging/descritores agora cobre snapshots por página, zero-fill,
IDs/contexto, aliases entre fontes/descritores/código/tabelas/scratch e exclusão
dos destinos completos. Produz/verifica somente bytes de descritores de fixtures,
sem seguir ponteiros físicos. Registros retidos coincidentes não comprovam
lifetime. Cenário trim3 + initrd reais e DT/recursos sintéticos: 8.317 sources,
33 descritores e 3 auxiliares somam ~32,63 MiB além dos 36 MiB de destinos,
~68,63 MiB contabilizados antes de outros custos. Sem alocador, build alvo,
integração, transferência ou operação no Quest. Próximo gate: comparar estratégias
de staging e orçamento antes de adaptar o loader.
[Staging e orçamento](reports/2026-11-18-relocation-staging-plan-host.md).

Comparação offline concluída: relocação ~68,63 MiB versus direto hipotético
~36,02 MiB com buffer de 4 KiB e transição igual assumida. Diferença ~32,61 MiB
em recursos contabilizados, não pico medido; page cache/outros custos excluídos.
Ambas mantêm Image CMA de 32 MiB. Direto exige posse/mapping/isolamento antes de
escrever e um caminho sem cópia novo/revisado; writer e streaming não existem.
Próximo gate é revisão de contrato/lifetime/cache/falhas, não ativação runtime.
Nenhum destino adquirido ou comando no Quest.
[Comparação e limites](reports/2026-11-18-staging-comparison-host.md).

Contrato documental da hipótese direta revisado: handles reais versus registros,
mapping/isolamento antes da escrita, streaming limitado, selagem de bytes versus
clean até PoC e falhas conhecidas versus conclusão incerta. Readback no mesmo
mapping não prova visibilidade após cache/MMU off. Nenhuma implementação/gate
runtime liberado; permanecem 64 grupos. Próximo passo: traços de fases/falhas
somente no host, sem writer ou integração.
[Contrato e matriz de falhas](reports/2026-11-18-direct-staging-contract-review.md).

Traços do contrato direto agora verificados por função pura de host: um pedido/
buffer por vez, progresso de arquivo/zeros, claims por fase, seal/boundary/clean
e estados terminais distintos para erro conhecido, erro irreversível e incerteza.
Recusa reads/cleanup/retry após falha, sem API de execução/liberação. Mesmo o
traço completo mantém posse, autorização, cache validado e boot_ready falsos.
65 grupos aprovados, nenhum destino adquirido ou comando no Quest. Próximo gate:
confrontar offline contrato com fontes/ABI stock e primitivas de mapping/cache.
[Traços, testes e limites](reports/2026-11-18-direct-staging-traces-host.md).

Confronto offline com fontes/ABI stock concluído, sem novo grupo de testes:
CMA/buddy têm pares exportados; `cma_release` não valida ownership e
`free_pages_exact` retorna void. Helpers `__flush_dcache_area` e
`__clean_dcache_area_poc` existem no fonte mas não na tabela de exports fornecida;
`flush_dcache_page` exportada só altera flag nesta árvore, não faz clean imediato.
Mapping/lifetime/PoC e entrada continuam abertos, sem adaptador/build/operação
no Quest. Próximo gate: alternativas de publicação de cache e fronteira real de
irreversibilidade, somente host. Permanecem 65 grupos aprovados.
[ABI, fontes e lacunas](reports/2026-11-18-direct-staging-stock-abi-review.md).

Revisão offline de publicação/fronteiras concluída: helper local de cache é só
candidato a estudo de prova, não implementação aprovada. Freezer pode congelar
observador; USB desconecta antes da PHASE 11; tentativa opcional de desativar
watchdog seguro sem inversa também a antecede. `release_devices` não comprova
rollback completo, e retorno de device shutdown não prova DMA quieta. Nenhum
gate runtime liberado; permanecem 65 grupos. Próximo passo: contrato por ranges/
última escrita de payload, código e tabelas, sem helper ou mudança no loader.
[Cache e fronteiras](reports/2026-11-18-cache-publication-boundary-review.md).

Ledger host de cobertura por intervalos implementado separadamente: seis recursos
de fixture (payloads/código/PGD/PUD), bytes inicializados, linhas dirty, claims de
PoC/I-cache e última escrita. Writes posteriores invalidam cobertura; checkpoint
não é selo permanente. Fronteiras de observação/transporte/efeitos sem inversa
são distintas e incerteza bloqueia eventos seguintes. 66 grupos aprovados,
nenhum helper/writer ou operação no Quest. Próximo gate: vínculo host entre layout,
traço de fases e ranges, sem admissão runtime ou relaxar selagem.
[Cobertura e última escrita](reports/2026-11-18-cache-publication-ranges-host.md).

Vínculo host implementado separadamente: layout/recursos exatos e uma timeline
de fases/publicação, com writes de payload derivados das conclusões de cópia/
zeros. Inicialização dos seis recursos antes de seal e cobertura no ponto de
final-clean exigidas; sem reabrir selagem. 67 grupos aprovados, incluindo trim3/
initrd reais com DT/recursos sintéticos e buffer declarado de 64 KiB. O traço
completo trim3/4 KiB excede o limite desta composição e não foi validado por ela.
Nenhuma admissão runtime/helper/writer ou operação no Quest. Próximo gate:
evidências reais de lifetime e contrato ABI/CFI do eventual helper, sem port live.
[Vínculo, limites e testes](reports/2026-11-18-staging-binding-host.md).

Revisão offline de evidências lifetime/ABI do eventual helper concluída, sem novo
grupo: lookup reserved_mem não incrementa referência; lock de memória até shutdown
não é lease genérico e admite ciclo potencial com CPU hotplug. ELF histórico tem
três calls diretos ao helper local, BTI e corpo leaf sem clobber x18; isso não
prova novo alvo indireto CFI, cache real ou handoff. Nenhum helper/gate runtime
liberado; permanecem 67 grupos. Próximo gate: critérios de aceitação do contrato
leaf direto antes de implementação; lifetime real continua independente.
[Lifetime e ABI/CFI](reports/2026-11-18-lifetime-helper-abi-evidence-review.md).

Contrato de aceitação do eventual helper leaf definido (L01–L14): chamada direta,
ABI estreita, CFI/SCS/BTI/PAC e ranges, com evidências e controles de rejeição.
Novo perfil exige proteção PAC de retorno; helper histórico não é controle
positivo completo. PASS de ABI não comprova PoC ou lifetime. Nenhum helper ou
verificador novo nesta etapa, permanecem 67 grupos e ~40% subjetivos. Próximo
gate: verificador estático read-only com fixtures negativas, sem implementação
de helper ou alteração do loader.
[Contrato e critérios](reports/2026-11-18-cache-leaf-acceptance-contract.md).

Verificador read-only parcial implementado: parser ELF/relocações bounded,
subconjunto BTI/registradores/PAC por controle de fluxo e aritmética uint64 de
ranges. Fixtures negativas, 200 mutações ELF e 500 casos aritméticos seeded;
68 grupos aprovados. ELF histórico é REJECT em L08, não controle positivo novo.
Resultado global sempre PENDING/REJECT; procedência/ABI C/CFI dos callers,
cache e lifetime não são inferidos. Sem helper/build/alteração de loader ou
operação no Quest; estimativa global ~40% permanece subjetiva. Próximo gate:
revisão dos limites e vínculo de procedência/ABI de callers/imports.
[Verificador e limites](reports/2026-11-19-cache-leaf-static-verifier-host.md).

Revisão do parser/callers concluída: nomes agora têm cache/limites individual e
cumulativo; queries de caller usam sweep ordenado, com teste de 10.000 casos.
Auditoria pontual do ELF histórico: 72 versões = 71 indefinidos + module_layout,
CRCs compatíveis e namespace VFS declarado. Quatro imports SCM vêm do provider
modular qcom-scm, não de vmlinux. Hashes/.cmd atuais não provam build reproduzido
ou ABI completa; contrato continua PENDING/REJECT. Permanecem 68 grupos, sem
helper/build/loader/dispositivo. Próximo gate: checagens reutilizáveis de
conteúdo/interfaces/política de imports, ainda read-only.
[Limites e evidência de callers/imports](reports/2026-11-19-cache-leaf-parser-caller-evidence-review.md).

Checagem reutilizável de imports/conteúdo implementada como API pura: versões/
indefinidos, CRC/provedor/tipo/namespace, licença/dependências declaradas, política
explícita e hashes. Substituição coerente de todos os inputs ainda não prova
build/autorização; resultado global sempre PENDING/REJECT. 69 grupos aprovados.
Metadados históricos consistentes não revogam REJECT PAC do leaf. Sem helper,
build, loader ou Quest. Próximo gate: pacote de evidências e plano de build
offline isolado do futuro candidato, antes de implementar/construir helper.
[Imports, política e limites](reports/2026-11-19-cache-leaf-import-policy-host.md).

Plano do futuro build isolado e pacote de evidências especificados (B0–B5):
inputs stock fixados, O=/M= novos, init de recusa sem endpoint, retenção de
caller sob Full LTO e política própria de imports. Nenhum fonte de candidato,
diretório de build, helper ou build criado/executado; permanecem 69 grupos e
~40% subjetivos. Próximo gate B0: revisar proposta de fontes/caller/linha/retorno
antes de implementação, sem loader, carga de módulo ou operação no Quest.
[Pacote e plano isolado](reports/2026-11-19-cache-leaf-isolated-build-plan.md).

Revisão textual B0 (2026-11-23): `cache_line_size()` usa máximo/CWG, não passo
DminLine. `read_sanitised_ftr_reg` é export público GPL presente no symvers e
oferece hipótese melhor para geometria sistêmica. Retenção __used/noinline não
foi comprovada no ELF; B0 permanece PENDING, sem candidato/build/Quest.
[Revisão B0](reports/2026-11-23-cache-leaf-b0-source-review.md).

Revisão adicional B0: entrada de CPU passa pela atualização do CTR; capabilities
finalizadas não bastam como prova de imutabilidade. Geometria externa não cabe
implicitamente na ABI v1. Config/Makefile favorecem ausência de tail-call, sem
prova do ELF. Próximo gate documental: proposta versionada de ABI/geometria,
sem candidato/build/Quest; B0 permanece PENDING.
[Hotplug e ABI](reports/2026-11-23-cache-leaf-b0-hotplug-abi-review.md).

Draft documental de ABI/geometria separado de v1: terceiro argumento de passo,
sem adoção ou mudanças em fontes/verificadores. Distingue passo mínimo S do
envelope de efeitos G para ownership; o arredondamento por S sozinho não prova
containment numa CPU com linhas maiores. B0 segue PENDING por contexto,
geometria/erratas, estabilização e artefato. Sem candidato/build/Quest.
[Draft de geometria explícita](reports/2026-11-23-cache-leaf-explicit-geometry-abi-draft.md).

Revisão de 2026-11-25: APIs públicas cpus_read_lock/trylock/unlock presentes no
symvers, hipótese apenas de seção pré-shutdown delimitada. Não manter lock
através de shutdown; envelope G, operação/erratas, contexto e ordem de locks
seguem pendentes. B0 PENDING, sem candidato/build/Quest.
[Envelope e pré-shutdown](reports/2026-11-25-cache-leaf-preshutdown-envelope-review.md).

Modelo host separado de envelope implementado: containment por G distinto do
passo S, domínio declarado limitado e overflow/zero/bordas. 4.185 casos
enumerados e 2.000 aleatórios; suíte completa com 70 grupos, zero falhas/skips.
Sem adoção do draft v2, mudança nos verificadores ELF/imports, candidato,
build, Quest ou novo push. G real/erratas/contexto continuam PENDING.
[Modelo de envelope](reports/2026-11-25-cache-effect-envelope-host.md).

Revisão de evidência de G: fonte cacheinfo aceita propriedades de linha ausentes;
getter per-CPU ausente do symvers e info_list liberada no hotplug. DT histórico
lido offline tem topologia mas zero propriedades line/block-size procuradas.
CWG fallback/consulta KVM de CCSIDR não fecham envelope. B0 bloqueado por
fundamento arquitetural/plataforma; sem helper/build/Quest ou push novo.
[Cacheinfo e evidência de geometria](reports/2026-11-25-cacheinfo-geometry-evidence-review.md).

Consulta oficial web autorizada: Linux 5.10 documenta garantia de alinhamento
DMA e bordas por página; implementação local dma_get_cache_alignment retorna
ARCH_DMA_MINALIGN, não medição. É hipótese condicional útil, não G comprovado
para leaf manual/pós-shutdown. URLs Arm tentadas retornaram 403, sem texto
normativo verificado. B0 PENDING, sem candidato/build/Quest ou push.
[Contrato DMA oficial](reports/2026-11-25-cache-dma-contract-official-review.md).

Revisão source-only do dispatcher DMA: sync pode dispensar manutenção,
traduzir IOVA ou copiar via SWIOTLB; wrapper Qualcomm depende de device/probe
interno. Substituição universal do leaf por sync_single rejeitada por contrato,
sem declarar API DMA defeituosa. Próximo estudo host: envelope por páginas
separado do passo S. B0 PENDING; sem candidato/build/Quest ou push.
[DMA sync não é flush genérico](reports/2026-11-25-dma-sync-not-generic-flush-review.md).

Modelo host de envelope por páginas implementado em perfil separado: extensão
inteira alinhada, passo S e página P distintos, containment e overflow.
525 casos enumerados e 2.000 aleatórios; 71 grupos aprovados, zero falhas/skips.
Não mede P/cache, não valida contrato DMA do leaf, não adota ABI v2.
Próximo gate host: vincular hipótese aos recursos/config declarados de staging,
sem confundir página com buffer de streaming. B0 PENDING; sem build/Quest/push.
[Envelope por páginas](reports/2026-11-25-cache-page-envelope-host.md).

Binding host de config/staging/páginas implementado: seletores ARM64+shift
explícitos, seis recursos e cada PoC claim conferidos. Caso trim3 com página
4 KiB/buffer 64 KiB passa aritmética; trace completo com buffer 4 KiB segue
recusado pelo limite de eventos. 72 grupos, zero falhas/skips.
Coordenadas são PA labels sintéticos, não mappings VA; sem adoção de ABI,
candidato/build/Quest ou push. Próximo gate: obrigações de mapping/aliases.
[Binding de páginas e staging](reports/2026-11-25-staging-page-binding-host.md).

Obrigações de mapping/aliases M01–M10 especificadas a partir da fonte local:
conversão não instala/retém mapping, vmap não prova PA contígua, memremap(WB)
pode reutilizar direct map, atributos/config não são PTEs atuais. Sem novo
verificador de mapping real, candidato/build/Quest ou push; B0 PENDING.
Próximo modelo host possível: projeções VA/PA explicitamente condicionais.
[Obrigações de mapping e aliases](reports/2026-11-25-mapping-alias-obligations.md).

Modelo estático host de projeção VA/PA implementado: envelope completo, até
64 segmentos, buracos/PA incompatível/overlap VA e atributos/W^X declarados.
2.000 pedidos sintéticos; 73 grupos, zero falhas/skips. Não lê PTEs, não prova
canonicalidade, alias inventory ou lifetime, nem se liga ainda aos eventos de
staging. Global PENDING/REJECT; B0 pendente, sem build/Quest/push.
[Projeção VA/PA host](reports/2026-11-25-mapping-projection-host.md).

Binding de projeções/staging implementado (2026-11-26): seis views, snapshot
declarado único, escritas derivadas/PoC nos mesmos índices, RW do writer e
colisões VA inter-recursos. 74 grupos, zero falhas/skips. Substituição coerente
dos VAs continua sem prova de mapping/continuidade. Sem candidato/build/Quest
ou push; próximo gate documental: invalidação temporal de evidência.
[Views estáticas e staging](reports/2026-11-26-staging-mapping-binding-host.md).

Contrato documental de invalidação temporal especificado: stale/unknown/context
review são estados da evidência, não garantias de hardware. Fonte pageattr/vmap
mostra efeitos em aliases, TLB lazy e ausência de rollback geral de PTEs.
Mudança/erro incerto não é continuidade por default; nenhum mecanismo de
retomada foi criado. Próxima camada host possível: estados de revisão e negativos.
B0 PENDING; sem grupo novo, build/Quest ou push.
[Invalidação temporal](reports/2026-11-26-mapping-temporal-invalidation-contract.md).

Modelo host de estados temporais implementado: invalidação por recurso/faixa,
contexto exigido no shutdown e freeze global após incerteza. Sem restore,
rebaseline ou consultas/cleanup após terminal. 2.000 casos de interseção;
75 grupos, zero falhas/skips. Estados de revisão não são hardware observado;
binding temporal/staging ainda pendente. B0 PENDING, sem build/Quest/push.
[Modelo temporal host](reports/2026-11-26-mapping-temporal-review-host.md).

Binding temporal/staging implementado: usos e fronteiras derivados dos índices
originais, notas opcionais só de invalidação. O cenário estático completo é
REJECT temporalmente por uso pós-fronteiras sem ponte de contexto demonstrada;
isso não afirma mappings destruídos ou boot impossível. 76 grupos aprovados,
zero falhas/skips. Nenhuma API de ponte/retomada ou bool de aprovação.
B0 PENDING; próximo gate: obrigações da ponte entre escrita/shutdown/manutenção,
separando revisão host de evidência real autorizada. Sem build/Quest/push.
[Binding temporal e lacuna de contexto](reports/2026-11-26-staging-temporal-binding-host.md).

Ponte de contexto CB01–CB10 especificada: fonte kexec mantém uma janela VA
após shutdown de CPUs e antes de MMU-off, mas KEXEC está desabilitado na config
stock preparada. Não transplantar cpu_soft_restart/__nocfi. Loader legado tem
reescrita opcional de code_page pós-shutdown; timeline host não é transcrição
desse modo. Recursos/mappings/isolamento reais continuam ausentes; B0 PENDING.
Sem grupo novo, build/Quest ou push.
[Obrigações da ponte de contexto](reports/2026-11-26-cache-context-bridge-obligations.md).

Lifetime até último VA revisado: init_layout é liberado após init; core refcount,
stack da task e SCS têm contratos distintos. Tabelas privadas pgd/pud não
comprovam retenção das tabelas do kernel antigo. ELF histórico confirma algumas
seções, não build/execução; ausência do nome qkx_execute não prova ausência do
caminho após LTO. LV01–LV08 definidos; B0 PENDING, sem grupo novo/build/Quest/push.
[Dependências de último acesso VA](reports/2026-11-26-last-va-dependency-lifetime-review.md).

Modelo host separa dependências retidas de recursos publicados: DAG limitado,
seis vínculos exatos, papéis core/provider/task/stack/SCS/active-tables/control
distintos. Ciclos, faltas, publicação indevida e init pós-retorno recusados.
77 grupos, zero falhas/skips. Contagens de labels não são páginas/bytes reais;
inventory/lifetime/refs/context bridge continuam não verificados. B0 PENDING,
sem candidato/build/Quest/push. Próximo gate: último uso/invalidação no grafo.
[Retenção e publicação host](reports/2026-11-26-dependency-retention-host.md).

Modelo host de último uso/invalidação de dependências implementado: perda
propaga a consumidores transitivos; marcador final impede uso posterior, sem
autorizar liberação. Init-return/fases/unknown terminal testados, 169 pares
vítima/consumidor. 78 grupos, zero falhas/skips. Contexto não avaliado nessa
camada; rejeição pós-shutdown anterior permanece independente. B0 PENDING,
sem refs reais/candidato/build/Quest/push.
[Lifetime de dependências host](reports/2026-11-26-dependency-lifetime-host.md).

Binding de dependências/staging implementado: requisitos conservadores por
índice de escrita/PoC, final-clean e entrada, sem descobrir acessos reais ou
inferir último uso. Vida útil declarada coerente continua PENDING e não apaga
REJECT da camada de contexto; resultado composto REJECT no full trace.
79 grupos, zero falhas/skips. Próximo gate: consolidar evidência/lacunas por
obrigação, separando revisão offline de recursos reais autorizados.
B0 PENDING; sem refs/candidato/build/Quest/push.
[Dependências e origens de staging](reports/2026-11-26-staging-dependency-binding-host.md).

Atualização de build: novo candidato QMP compilado com sucesso, com provedores
AOSS/QMP embutidos; verificador de artefatos e layout aprovados. Image SHA-256
`b1cca22c48f2a22e67229cc99b9bcd0778f019ad759130d142e6887a476e7e5b`.
É separado do candidato original e **não foi iniciado no aparelho**.
[Resultado completo](reports/2026-11-16-qmp-build-result.md).
Uma cópia DT diagnóstica foi preparada e rechecado o layout, com revisão
limitada dos bootargs RAM-first; não é validação de todos os parâmetros herdados.
SHA-256 DT `212b80a051570874811ef504dcf4356cfd4226a262851dd84ed0c70089be8a09`.
[Escopo e testes](reports/2026-11-16-qmp-diagnostic-dt.md). Contagem histórica desta seção: 41 aprovações.

O projeto produziu um kernel candidato, initramfs BusyBox e DTB mínimo USB2,
além de um loader corrigido e ferramentas de investigação. **Não houve boot
validado do segundo kernel.** O caminho antigo de execução permanece bloqueado
sob CFI; nenhum teste de retorno simples comprova o handoff completo.

Os principais bloqueios são captura recuperável dos logs, protocolo de CPUs,
quiescência de DMA/SMMU/dispositivos e entrada arquitetural completa. O alvo
inicial não inclui discos montados nem uma instalação SteamOS.

## Últimos resultados no aparelho

Consulta única autorizada concluída: **13 descritores dinâmicos localizados**,
396 MiB (380 MiB baixos + 16 MiB altos). Uma inserção; módulo/sysfs/temporário
removidos e ausência reconferida no mesmo boot, CPUs `0-5` inalterados. Nenhuma
pausa de CPUs, leitura de PFNs/conteúdo físico ou aquisição de páginas. Não
repetir a consulta: a autorização de inserção única foi consumida.
[Endereços e limites](reports/2026-11-17-reserved-descriptor-result.md).

O boot coincide com a coleta RO DT/iomem/zonas e com o envio interrompido
anterior. Esse envio teve zero inserções; o caminho temporário antigo foi
confirmado ausente após reconexão. A transferência em blocos passou na retomada.
A nova captura pertence a outro boot em relação a PMSG/pageblocks históricos.
[Mapas](reports/2026-11-17-memory-map-device-result.md),
[auditoria](reports/2026-11-17-dynamic-reservation-audit.md) e
[falha de transporte histórica](reports/2026-11-17-reserved-descriptor-preparation.md).

Última amostra autorizada de pageblocks: 11 MOVABLE e 2 UNMOVABLE, todos na
zona DMA; callback de 2,604 µs e cleanup confirmado. O boot dessa amostra é
posterior às capturas PMSG/DT anteriores; não misturar as procedências.
[Resultado](reports/2026-11-16-pageblock-device-result.md). Nenhuma posse de
RAM ou segurança DMA foi demonstrada.

Teste autorizado de marcador PMSG em 2026-11-16: escrita única, marcador
único no ring lógico no offset 66.248, snapshot de 589.824 bytes íntegro,
boot ID consistente e remoção confirmada de módulo/temporários. **Aprovado
somente para emissão e captura no mesmo boot**, sem reset. Não valida WARM,
early-root ou callbacks finais. [Relatório](reports/2026-11-16-pmsg-same-boot.md).

Coleta inicial de 2026-11-16, anterior ao marcador no boot anterior: 589.824 bytes passaram com hashes
e boot ID conferidos, seguida de remoção confirmada do módulo. PMSG tem 712
bytes e cauda zerada. Magisk começou aos 69,49 s, antes do panicreporter
observado aos 80,46 s; uma execução anterior desse consumidor não foi excluída.
Portanto, early-root e retenção WARM continuam não validados. Consulte o
[relatório da sessão](reports/2026-11-16-continuity.md) e o
[próximo experimento proposto](NEXT-EXPERIMENT.md).

| Experimento | Resultado | Limite |
|---|---|---|
| Preflight RO do loader | insmod/rmmod 0 | Não executa shutdown ou salto |
| CPU1 | desligou/restaurou, `0-5` ao final | Não valida todos os CPUs |
| EFI | boot/runtime/reset indisponíveis | Bloqueia essa alternativa de reset |
| Snapshot ramoops | 589.824 bytes, hashes conferidos, unload 0 | Cópia inicial pode concorrer com escritores |
| Modo reset | COLD=0, panic=-1 | Snapshot não prova modo do reset anterior |
| Guard reversível | 0 → 1 → 0, cleanup confirmado | Não executa firmware |
| Pedido WARM | modo1/owned1 antes, ack ADB0 | Handler de firmware não observado |
| Captura após pedido WARM | marcador ausente; pmsg atual712 bytes, restante zerado | Houve resets completos adicionais do Singularity |

O usuário esclareceu que os resets intermediários foram automáticos durante
as tentativas de root. Na quinta tentativa o root voltou sem novo reset
forçado. Assim, a captura final atravessou uma sequência não isolada de boots.
**Não classificar esse caso como uma demonstração de que WARM perde RAM.**

## Decisão de continuidade

| Candidato separado | Estado atual | image_size |
|---|---|---|
| QMP | Compilado e checado, sem boot | 43,125 MiB |
| USB trim1 | Compilado e checado, sem boot | 39,125 MiB |
| USB trim2 | Image-only compilado e checado, sem boot | 35,9375 MiB |
| USB trim3 | Image-only compilado e checado, sem boot | 31,25 MiB |

O maior trecho MOVABLE da amostra histórica tem 24 MiB; os tipos não foram
revalidados no boot da nova coleta RO. Nenhum dos quatro cabe nesse trecho antigo;
reduzir só initramfs/DT não resolve. Nenhuma nova base foi selecionada ou
adquirida. [Geometria](reports/2026-11-16-placement-geometry.md),
[trim1](reports/2026-11-16-usb-trim-result.md) e
[trim2 concluído](reports/2026-11-17-usb-trim2-result.md).

**Direção de aquisição em avaliação:** APIs CMA padrão + buddy separadamente
para initrd/DT, sem varrer PFNs arbitrários. ARM64 não exige uma janela única
para os três artefatos; a anterior de 40 MiB era conservadora. O descritor do
pool padrão observado tem 32 MiB; trim3 atende ao teto com image_size de 31,25 MiB.
A margem de tamanho de 0,75 MiB não é folga CMA: o pedido arredondado ocupa
todos os 32 MiB nominais, sem capacidade nominal restante. Image/initrd/DT
somam pedidos de 36 MiB; a janela combinada ainda não cabe no pool.
Identidade runtime do ponteiro CMA padrão, disponibilidade e contrato de uma
alocação ainda não foram validados. Nenhuma chamada de alocação ou nova carga
de módulo foi feita nesta etapa; os candidatos anteriores permanecem intactos.
Não usar pools dedicados.
Meta de tamanho concluída: trim3 remove apenas BTF embutido, KALLSYMS_ALL e
KUnit, mantendo símbolos de funções/DWARF/pstore e proteções. Próximo marco:
revisar plano de identidade CMA padrão, ABI/lifetime e rollback, antes de
qualquer experimento separado e explicitamente autorizado. Layout separado
ainda não implementado no loader; nenhuma posse ou prontidão para boot.
[Método, orçamento e critérios de interrupção](reports/2026-11-17-stock-allocation-decision.md).
[Preparação trim3](reports/2026-11-17-usb-trim3-preparation.md).
[Resultado trim3](reports/2026-11-17-usb-trim3-result.md).

Plano de identidade CMA separado da aquisição e modelo host revisados:
comparar ponteiro padrão/priv antes do accessor de nome, rejeitar inconsistências,
devolver referência OF e não repetir tentativa. **42 testes host aprovados**;
na etapa do plano, nenhum módulo novo preparado/carregado ou identidade runtime confirmada.
[Escopo, gates e limpeza propostos](reports/2026-11-17-default-cma-identity-plan.md).

Consulta C e controlador backend-free implementados em `quest3/cma-identity-query/`:
**44 testes host aprovados**, incluindo corpos C reais com mocks e falhas de
transferência/inserção/limpeza simuladas. Controlador desarmado, sem hash de
binário aprovado ou transporte real. Essa foi a etapa do protótipo, anterior ao
build stock abaixo. [Protótipo](reports/2026-11-17-default-cma-identity-prototype.md).

Build stock ARM64 da consulta agora concluído em saída separada: .ko de
280.784 bytes, 23 versões/CRCs conferidos no ELF contra a tabela stock, imports
restritos e CFI/SCS/Full LTO/MODVERSIONS mantidos. **45 testes host aprovados**.
Artefatos/logs arquivados; controlador continua desarmado, sem transporte live,
nenhuma carga no Quest. Próximo marco: revisão de fonte/transporte/reconciliação
antes de qualquer nova autorização específica; não autoriza alocação.
[Build e limites](reports/2026-11-17-default-cma-identity-build.md).

Revisão de transporte/recuperação concluída com correções: timeout/resposta sem
fence, interrupção ou falha do journal agora bloqueiam **todos** os comandos
posteriores, pois insmod/dd podem continuar ativos. Guardas remotas de boot/token
acrescentadas; **46 testes host aprovados**, sem alterar o .ko ou operar no Quest.
Uso live continua bloqueado por recibo remoto/quiescência, lease/isolamento de
caminhos e adaptador ADB/su ainda não revisados/implementados.
[Achados e runbook](reports/2026-11-17-cma-transport-recovery-review.md).

Referência filesystem de recibos/lease implementada somente no host: claims e
receipts imutáveis, pinagem de diretório/inode da trava, bloqueio após crash sem
recibo e fd herdável sem LOCK_UN prematuro. **47 testes host aprovados**. Não é
supervisor remoto, não despacha ações e não foi integrada ao controlador; gates
de Android/filesystem/SELinux, caminhos/lease canônicos, reconciliação e ADB
continuam abertos. Nenhuma operação no Quest ou alteração do .ko.
[Referência e limites](reports/2026-11-17-cma-receipt-lease-reference.md).

Núcleo supervisor C agora testado somente com fixtures do host: fork/exec por
FD, wait/reap, captura bounded separada, recibo persistido antes da resposta e
lease herdada após SIGKILL. Default desarmado; **48 testes host aprovados**.
Recibo v2 não migra o ledger v1 automaticamente. Ainda sem build Android/Bionic,
dispatcher stock, bootstrap/catálogo nativos ou integração com controlador/ADB.
Nenhuma operação no Quest; .ko/Image preservados.
[Resultado e gates](reports/2026-11-17-cma-native-supervisor-host.md).

NDK oficial r30/30.0.16248370 baixado com autorização e preparado somente em
`.work/android-ndk-r30/`: tamanho/SHA-1 publicados e CRCs conferidos, SHA-256
local registrado. Clang 21 inicia no host; kernel/módulo seguem na toolchain
anterior. **48 testes host reconferidos**, sem instalação global ou Quest.
Toolchain preparada antes do build abaixo; download não prova ABI/runtime nem
autoriza implantação.
[Preparação e procedência](reports/2026-11-17-android-ndk-r30-preparation.md).

Primeiro build ARM64/Bionic API28 concluído e checado offline: main desarmado
de 5.608 bytes e linkcheck de 23.576 bytes, ambos com main write/retorno 77 no
disassembly. PIE/NX/RELRO/NOW, dependências libc.so/libdl.so e metadados API/NDK
conferidos. Full LTO/CFI trap userspace registrados; SCS userspace não presumido
sem runtime revisado. **49 testes host aprovados**; nenhum Android ELF executado
ou enviado ao Quest, .ko/Image e proteções kernel preservados. Restam dispatcher,
bootstrap/catálogo v2, recuperação, ABI/runtime e autorização específica.
[Artefatos e limites](reports/2026-11-17-cma-native-android-build.md).

Bootstrap/catálogo v2 revisados: v2 não registra ordem/predecessor, então não
serve sozinho para admissão sequencial. Observador host explícito implementado
com pins/boot/lease e manifesto esperado, validando recibos C reais de fixtures
sem migrar o ledger v1 ou descongelar o controlador. **50 testes host aprovados**;
replay/cleanup/retomada/durabilidade do ACK continuam não autorizados/demonstrados.
Nenhum C/ELF Android, kernel ou módulo alterado. Bootstrap/writer nativos e
envelope encadeado seguem gates abertos, sem operação no Quest.
[Contrato proposto e testes](reports/2026-11-17-cma-v2-catalog-bootstrap-review.md).

Rascunho v3 não executável modelado: seis papéis tipados, ordinal/nonces,
compromisso do receipt anterior com outcome e checkpoint local explícito.
**51 testes host aprovados**, incluindo cauda reescrita/recalculada: hashes
provam consistência, não autenticidade/história; partes não ancoradas nunca
liberam execução. Vetores sintéticos preservados. Nenhum writer/bootstrap
nativo, integração, migração ou operação no Quest; binários C/Android/kernel
anteriores preservados. [Rascunho e limites](reports/2026-11-17-cma-v3-chain-draft.md).

Bootstrap nativo separado, padrão desarmado, validado apenas com fixtures de host:
raiz fixa exclusiva sob pai previamente ancorado, lease e publicação de metadados
sem sobrescrita; falhas/estado parcial permanecem barreiras, sem takeover.
**52 grupos host aprovados, zero falhas/ignorados**, incluindo substituições,
concorrência, SIGKILL e perda de resposta. Observador separado apenas propõe pins;
não importa, ativa, admite, migra ou retoma. Sem build Android deste componente,
integração com controlador ou operação no Quest. Bootstrap de produção/ACK local
durável, writer e dispatcher seguem pendentes.
[Resultado e limites](reports/2026-11-17-cma-native-bootstrap-host.md).

Build Android separado do bootstrap concluído offline: API28/Bionic/NDK r30,
main desarmado mínimo de 5.608 bytes e núcleo retido de 17.688 bytes, ambos com
main limitado a write/retorno 77. Flags Full LTO/CFI, stack protector, FORTIFY,
x18 reservado e PIE/RELRO/NOW verificadas em evidência local; SCS userspace não
habilitado e enforcement/runtime não testados. **53 grupos host aprovados**,
zero falhas/ignorados. Nenhum ELF Android executado/transferido, nenhum pin
importado, writer ativado ou operação no Quest. Artefatos anteriores preservados.
Próximo gate: ACK/importação local durável, ainda sem admissão.
[Build e limites](reports/2026-11-17-cma-bootstrap-android-build.md).

Referência de journal local de ACK/importação implementada apenas para fixtures:
intent/ACK/import publicados separadamente sob raiz/lease fixadas, com checkpoint
devolvido ao mesmo writer vivo. Falha congela a instância; reinício só permite
observação, sem reconstruir checkpoint ou writer a partir de arquivos completos.
**54 grupos host aprovados**, zero falhas/ignorados, incluindo fsync incerto,
SIGKILL e corrupção antes do retorno. Completion é uma fixture, não validação de
transporte; flags reais de importação/admissão/ativação continuam falsas. Sem
rebuild Android, integração ou operação no Quest; artefatos anteriores preservados.
[ACK local e gates restantes](reports/2026-11-17-cma-bootstrap-local-ack.md).

Contrato puro de completion do bootstrap acrescentado: frame nonce/status
existente + resposta/recibo exatos + wait/streams/boot fornecidos, sem afirmar
autenticidade das observações. Comparação de reinício exige compromisso de
checkpoint externo anterior; bytes coincidentes não recuperam writer nem
habilitam importação/retomada. **55 grupos host aprovados**, zero falhas/ignorados,
incluindo cauda reescrita/recalculada. Nenhum publisher de âncora externa,
integração de journal/controlador, rebuild Android ou operação no Quest.
Mecanismo de âncora e origem confiável de completion continuam pendentes.
[Contrato e limites](reports/2026-11-17-cma-bootstrap-completion-contract.md).

Direção de âncora escolhida pelo usuário: witness separado, começando apenas por
testes locais sem instalar serviço. Referência host SQLite FULL/Ed25519 criada:
vínculo único por pending em cada base, verificação com chave pública anterior,
declarações distintas de publicação/observação e reopen somente read-only.
**56 grupos host aprovados**, zero falhas/ignorados. Teste explícito mostra que
duas bases com a mesma chave podem assinar histórias conflitantes: isolamento,
rollback/não-equivocação, cliente/política e deployment continuam pendentes.
Sem chave operacional, rede/serviço, integração, rebuild Android ou operação no
Quest; nenhuma assinatura habilita importação/admissão ou retomada.
[Witness e limites](reports/2026-11-17-cma-bootstrap-witness-host.md).

Auditoria read-only de declarações do witness acrescentada: comparação com digest
anterior do caller e artefato portátil com duas assinaturas para bindings distintos
do mesmo pending. **57 grupos host aprovados**, zero falhas/ignorados. Detecta
somente conflitos apresentados; testes preservam limites de fork oculto, âncora
autoselecionada e duplicatas que não contam como votos. Nenhum resultado permite
retomada/importação ou prova causa/ordem/ausência global de rollback. Witness e
controlador anteriores preservados, sem integração, serviço/rede, rebuild Android
ou operação no Quest. Proteção preventiva e política do cliente seguem pendentes.
[Auditoria e limites](reports/2026-11-17-cma-witness-signed-conflict-audit.md).

Wrapper host de identidade/política do cliente do witness acrescentado: chaves
prévias distintas, scope exato de digests/ações, challenge/submission/response
assinados e claim de nonce em memória antes da delegação. **58 grupos aprovados**,
zero falhas/ignorados. Rejeições congelam gate e witness; testes de trace confirmam
ausência de consultas delegadas para mensagens inválidas/repetidas. Reutilização
forçada de sessão de teste recria challenge: não há prova de anti-replay durável
ou rollback. API raw do witness continua sendo fixture, não endpoint autenticado.
Sem provisionamento, serviço/rede, integração, rebuild Android ou operação no
Quest; origem da política, isolamento e proteção preventiva continuam pendentes.
[Política do cliente e limites](reports/2026-11-17-cma-witness-client-policy-host.md).

Usuário escolheu log e monitor independente como próxima direção, apenas offline.
Modelo bounded implementado: três chaves distintas, heads Merkle assinados,
checkpoint anterior do caller e varredura completa de até 128 entries. Rejeita
redução/reescrita/reordenação, prefixo incompleto e bindings conflitantes anexados.
**59 grupos host aprovados**, zero falhas/ignorados. Baseline antigo ainda permite
ao signer-modelo produzir outra branch: persistência/frescor da âncora atual e
isolamento operacional continuam pendentes. Sem store de log/monitor, serviço,
rede, integração, rebuild Android ou operação no Quest; artefatos preservados.
[Log/monitor e limites](reports/2026-11-17-cma-witness-log-monitor-host.md).

Store host do monitor implementado: validação unsigned separada, intenção com
predecessor único confirmada em SQLite FULL/fsync antes da assinatura e publicação
atômica de checkpoint/head por CAS. Falhas congelam; raiz existente bloqueia novo
writer e reinício é somente inspeção read-only, sem recuperar ACK ou importar
âncora. **60 grupos aprovados**, zero falhas/ignorados; teste específico passou
também no filesystem do projeto. Snapshot antigo no mesmo inode é detectado
apenas se o caller preservar âncora externa mais recente: independência/frescor
e recuperação operacional seguem pendentes. Modelo log/monitor foi refatorado
sem alterar bytes assinados; fonte anterior arquivado. Sem deployment, rede,
integração, rebuild Android ou operação no Quest.
[Store e limites](reports/2026-11-17-cma-monitor-anchor-store-host.md).

Planejamento offline fora da janela fixa: nove intervalos com geometria para
40 MiB, incluindo bancos acima de 4 GiB. A exclusão explícita dos 13 intervalos
dinâmicos localizados não altera esses nove intervalos; todos já estavam fora
deles. Isso não demonstra disponibilidade: nenhum tipo de pageblock novo foi
medido, base escolhida ou página adquirida. Não ampliar sondagem com pausa de
CPUs sem plano e autorização próprios.
[Resultado e limites](reports/2026-11-17-memory-survey-planning.md).

Revisão offline de lifetime: mem_buf usa remoção de subseções sem passar
pelas notificações normais de offline. Módulos relevantes aparecem na captura
anterior, sem prova de que estejam removendo uma janela de interesse. Leitor
CPU, callback iomem ou notifier não substituem exclusão de hotplug de memória.
Contrato de lifetime para varredura permanece aberto; não ampliar stop_machine
ou carregar nova sonda com base apenas nas bases CMA agora conhecidas.
[Fonte, exports e modelo host](reports/2026-11-17-memory-lifetime-review.md).

Rastreio posterior delimitou remoção mem_buf normal aos SGLs aceitos/importados
e adicionados por S1, com rollback só do prefixo bem-sucedido. Nova importação
conflitante com recurso BUSY é recusada, mas isso não prova histórico/procedência
dos nove intervalos. DT supplier bloqueia ALLOC, não elimina RETRIEVE no fonte.
Helpers de unmap não revalidam por si mesmos a propriedade de cada região;
endereços dos SGLs ativos não estão inventariados. Nenhuma janela declarada
imune, nova sonda carregada ou operação no Quest nesta revisão.
[Regiões alcançáveis e limites](reports/2026-11-17-mem-buf-removal-ranges.md).

Alternativas de procedência revisadas offline: removable só reflete config;
DMA-BUF sysfs fornece nome/tamanho, não SGL, e sua criação é assíncrona. Os
nove intervalos cruzam 60 seções de 128 MiB: 56 totalmente cobertas por System
RAM e quatro com buracos no snapshot. Nenhuma classe prova imunidade vendor,
procedência contínua de boot ou lifetime dos PFNs. Não foi preparada nova
sonda nem feita operação no Quest.
[Limites das interfaces e cobertura](reports/2026-11-17-memory-provenance-limits.md).

Coletor de DT/iomem/zonas preparado e testado com ADB simulado, com boot
antes/depois, hashes, recusa de dados incompletos e saída privada sem sobrescrita.
Primeira execução no Quest aprovada, sem carregar módulos ou pausar CPUs.
[Contrato e uso](reports/2026-11-17-memory-map-collector.md).

Bloqueios independentes continuam abertos:

- **Posse da RAM:** a janela contém páginas ocupadas e tipos mistos. A API
  vendor alloc_contig_range tem cinco argumentos e exige contrato próprio;
  não houve aquisição/migração. A sonda original sem sincronização continua
  recusando hotplug. [Memória](reports/2026-11-16-memory-ownership.md).
- **Handoff CFI/CPUs/DMA:** 18 referências privadas do fonte não estão nos
  exports stock fornecidos. Callbacks tipados não resolvem contexto atômico,
  CPU_OFF ou quiescência. [Auditoria](reports/2026-11-16-handoff-api-audit.md).
- **AOP/QMP:** provedores agora embutidos nos novos candidatos, mas handshake
  e estado herdado Anorak não foram validados. Patches Pro são referência,
  não uma configuração transplantável. [Dependências](reports/2026-11-16-qmp-dependencies.md).
- **Logs:** PMSG no mesmo boot passou, mas captura anterior aos consumidores
  e callbacks finais continua pendente. O dmesg preservado começa tarde demais
  para excluir execução anterior de panicreporter.
  [Linha do tempo](reports/2026-11-16-startup-timeline.md).

O histórico das preparações, recusas e etapas intermediárias permanece nos
relatórios vinculados no README, sem sobrepor estados antigos ao resumo atual.

Suspender repetições do mesmo teste e manter Android/root estáveis. O próximo
método precisa ler o conteúdo antes das novas tentativas de root ou usar um
transporte independente. Nenhum early-root hook foi demonstrado com esta
instalação do Singularity; BOOT_COMPLETED não garante ordem anterior ao init
que inicia panicreporter. UART ou outro canal externo exige validação real de
hardware/pinagem; não há configuração pronta comprovada neste repositório.

Não executar `execute=1`, ensaios físicos ou um novo reset WARM como se os
bloqueios já estivessem resolvidos. Não há necessidade de flash de partições
para examinar os resultados publicados.

## Artefatos de referência

- Image: `cee2f89539dba8ec4c87351ccef350ba2a614dfd2b47778588c95c580e96234d`.
- Initramfs USB: `32dce3695e184dbea3738c0750d76ae211fe19b564cc23e83375cad04d19e34e`.
- DT USB gerado no computador: `ef9a2557908b0904e5b96683ca52696a0bc080fccd9ddea4fda73e4126ce7367`.
- DT diagnóstico: `9604a24fad0e33c78fb2f78ecc133f5e4774350947dc2c9dd2ada07495c76e6d`.
- Módulo local do usuário com layout: `9b69276030ffe896751cf7c1d6f5d2ddde7ebdfd5bfe37e52efe86585959f6f6`.
- Snapshot RO: `403c9161a293cb6ce322c3ec0412268026c77e21b68f741c9436025f01993e2d`.
- Guard: `1b1e60ac53583e7c70058b839758348756d1a7ac739a993482104f9c17e6c829`.

Os hashes são identificadores de artefatos específicos. Compilações locais
podem variar por metadados/toolchain; um release string igual não comprova
equivalência binária. Os manifestos calculados nesta publicação descrevem os
arquivos efetivamente incluídos, sem substituir a história dos testes.
