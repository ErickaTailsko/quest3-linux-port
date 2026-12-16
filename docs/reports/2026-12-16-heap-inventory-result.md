# Captura 05 e inventário de DMA heaps 03

Captura independente, 698.964 bytes em 43 blocos, 47 etapas conhecidas.
O SHA integral e o boot coincidiram com a leitura 02. Os 32 bytes distintos
da captura 04 estão no `reg` RPC e no unit-address correspondente. Demais
4.365 nós, reservas e cabeçalho iguais; roundtrip `dtc` dos dois DTs validado.
Essa comparação é offline; a leitura 03 exigiu o SHA bruto novo.

Após enumeração única, a consulta verificou boot, UID, release, config e DT,
listou apenas nomes em `/sys/class/dma_heap` e confirmou o boot ao final.
As duas etapas terminaram com sucesso. Não se abriu nenhum heap.

| Correspondência de nome com DT ou fonte | Entradas |
|---|---:|
| CMA dedicado | 7 |
| Carveout seguro | 1 |
| Sistema protegido | 2 |
| Sistema comum, nome e alias | 2 |

Dos oito nomes CMA no DT, um não apareceu. Isso não identifica a causa,
espaço livre ou disponibilidade do pool. O vínculo por nome não comprova
identidade interna do driver. Na fonte `qcom_system_heap.c:409–486`, o
alias reutiliza a configuração do heap. A implementação scatter-gather não
garante contiguidade física, conforme a [revisão](2026-12-16-heap-interface-review.md).

Não foi identificada uma interface apropriada para reter a Image de 28 MiB.
Sem pedidos de memória, módulos ou handoff. As verificações anteriores
permanecem registradas com seus resultados originais. Evidências privadas:
`buddy-imagefit-dtb-capture-05/` e `heap-interface-read-03/` em `private-diagnostics/`.
