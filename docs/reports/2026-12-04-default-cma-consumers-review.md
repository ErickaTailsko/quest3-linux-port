# Consumidores do CMA padrão — mapeamento de fonte/DT, sem nova operação no Quest

## Resultado

**Há consumidores plausíveis do CMA padrão que não são buffers dos heaps CMA
Qualcomm expostos ao userspace.** A leitura local de fonte, config e DT separou
esses caminhos. Não identifica ainda as reservas físicas atuais nem entrega
uma janela livre.

Nenhum comando novo no Quest, módulo, tracing ou teste de alocação foi executado.
O intento diagnóstico 05 e seus registros permanecem fechados.

## O que o DT/config realmente mostram

DT bruto capturado e revisado, SHA
`6585b88443fb974d60956d5db9801bd47b203e2bb77f1ed23afb4dc563d5515a`.
Config stock previamente capturado e ligado às âncoras dos ensaios.

| Caminho | Evidência | Limite |
|---|---|---|
| 8 heaps Qualcomm tipo CMA | Todos têm memory-region para pools dedicados; nenhum para linux,cma | Não atribuir seus buffers diretamente ao default |
| Backend qcom,iommu-dma | Único nó com referência **explícita** ao linux,cma nesta captura | DT disponível não prova driver bound no boot atual |
| Heap CMA genérico / ION | DMABUF_HEAPS_CMA e ION desabilitados | Não são rotas compiladas neste perfil; não exclui customizações externas |
| QCOM_IOMMU_UTIL | Config=m, módulo presente em captura histórica | Módulo carregado não é prova de sucesso do probe do device atual |
| DMABUF_SYSFS_STATS | Config=y, fonte oferece exporter_name/size | Não oferece pool CMA, PA ou janela livre |

Os oito heaps são secure-cdsp, adsp, sp-hlos, audio-ml, user-contig, qseecom,
qseecom-ta e display. O heap secure-sp-tz é tipo carveout, não CMA.
Phandles foram resolvidos, não inferidos por semelhança dos nomes.

No caminho `qcom_dt_parser.c:67–102,172–179`, memory-region inicializa o
device. `qcom_cma_heap.c:162–175` exige dev->cma_area e usa essa área; **não
há fallback implícito do heap sem memory-region para o CMA padrão**.
`cma_heap_allocate` chama cma_alloc na área do heap e exporta com o nome do
heap. Pools dedicados não podem ser emprestados para Image.

Isso não exclui usos **indiretos** de DMA por esses drivers para metadata,
mapeamentos ou outros buffers. A lista de nós explicitamente ligados não é
inventário exaustivo de todos os callers do default-CMA.

## Candidatos relevantes no caminho default

### 1. Backend DMA/IOMMU Qualcomm — vínculo mais direto no DT

`drivers/iommu/qcom-dma-iommu-generic.c:665–695` inicializa memory-region
do device e guarda dev->cma_area. A captura aponta para linux,cma.
O probe só retorna sucesso depois de inicializar seu pool atômico.

`279–329`: tamanho fonte padrão **256 KiB**, alocado por
qcom_dma_alloc_from_contiguous; nesse setup não há fallback buddy se a
aquisição CMA falha. O driver cria um gen_pool e conserva a alocação.
`74–114`: outros pedidos DMA sem área própria podem usar a mesma área.

`qcom-iommu-util.c:457–490` registra esse driver durante init. O nome do driver
é `qcom_dma_iommu`. Confirmar seu vínculo no sysfs é uma observação pequena e
útil, mas ainda não mede endereço, consumo adicional ou maior janela.
Não usar unbind/remove; suppress_bind_attrs já é definido na fonte.

### 2. Pools DMA atômicos genéricos

`kernel/dma/pool.c:59–100` usa o CMA padrão se a área satisfaz os limites de
zona; se não conseguir, pode recorrer a alloc_pages.
A expansão em background está em `148–162`; os pools não têm shrink normal.
Tamanhos iniciais dependem de coherent_pool ou memória total (`190–220`).

Não atribuir o tamanho nominal integral ao CMA: houve possibilidade de fallback
buddy, múltiplos pools/zonas e expansão. A listagem de DMA-BUF não contabiliza
essas reservas internas. Debugfs de tamanhos não está disponível nesse config.

### 3. Minidump — buffers internos fora da lista DMA-BUF

`minidump_memory.c:233–277` chama diretamente
cma_alloc(dma_contiguous_default_area, ...) e conserva a faixa se a chamada
msm_minidump_add_region não retorna erro negativo.

`minidump_log.c:140–144,1147–1150` prevê dois buffers de **256 KiB**:
DMABUF_INFO e DMABUF_PROCS, total nominal 512 KiB. Eles servem para registrar
diagnóstico sobre DMA-BUF, mas **não são DMA-BUFs exportados**.
PAGE_OWNER e SLUB_DEBUG estão desabilitados, portanto os buffers opcionais
dessas duas funções não devem ser somados a este perfil.

Detalhe importante da fonte com MINIDUMP_PSTORE_ONLY=y:
`msm_minidump.c:284–289` ignora regiões não-pstore, mas retorna um valor
não negativo. O wrapper só libera a alocação se ret<0; logo, se CMA tiver
sucesso, pode conservar esses buffers mesmo sem registrá-los na tabela pstore.
Não se pode concluir “pstore-only, portanto zero consumo CMA”.

É uma **possibilidade demonstrada na fonte**, não confirmação de que as duas
alocações ocorreram neste boot, nem atribuição do bloqueio de 28 MiB a elas.
O init ignora o retorno dessas solicitações, então driver bound sozinho não
prova que elas tiveram sucesso. Não desativar minidump/logs para testar.

## Por que esses tamanhos não explicam sozinhos a janela bloqueada

O bitmap não foi lido, e a colocação das reservas continua desconhecida.
28 MiB em 32 MiB com align=2 MiB tem três janelas sobrepostas. Mesmo uma
reserva pequena em uma região comum pode impedir todas; uma reserva pequena
na borda pode não impedir. Somar 256/512 KiB não informa posição ou maxchunk.

Não são provados vazamento, fragmentação específica ou consumidor culpado.
O resultado instrumentado anterior continua limitado à busca sem janela
compatível antes de ACR no intento 05, sob a fonte revisada.

## Próxima observação útil — proposta, não executada

Coleta **somente leitura**, com boot antes/depois, limitada a:

- Vínculos de devices dos drivers `qcom_dma_iommu` e `qcom-minidump` no sysfs.
- Estado carregado do módulo qcom_iommu_util, se o arquivo público existir.

Limite proposto de saída total 16 KiB, sem recursão, debugfs, processos/fds,
endereços físicos, stack traces ou comandos de escrita. Isso permite confirmar
se os candidatos de fonte/DT estão efetivamente vinculados no boot observado.
Não promete identificar todos os holders, ler bitmap ou localizar a janela.

Não propor varredura ampla de `/proc/*/fdinfo` como primeiro passo: além de
privacidade/volume, DMA-BUF exporter+size não prova uso de linux,cma, e buffers
atômicos/minidump não aparecem nesse inventário.

É necessário escopo explícito antes dessa observação no Quest. Não houve
nova autorização de alocação, tracing, liberação, driver shutdown ou reset.

## Artefatos e limites

`quest3/cma-consumer-review/review.py` e testes novos extraem os vínculos de
DT/config sem ADB; resultados em `consumer-wiring.json`. O JSON sanitizado
omite PA, unit-address e valores de phandle/capability. Ausência/duplicata/
referência inválida e múltiplas regiões em heap CMA são recusadas.

Suíte: **96 grupos aprovados**, zero falhas/ignorados, um grupo host novo.
Nenhuma observação de hardware nova é contada por esse grupo.
Evidência privada: `private-diagnostics/cma-consumer-review-01/`.
Sem mudança de kernel, proteções, Image, módulo diagnóstico, commit ou push.
