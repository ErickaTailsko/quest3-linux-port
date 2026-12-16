# Admissão ACR: notificadores e zonas históricas

**Decisão:** não usar o registro de notifier como trava de hotplug, nem os
totais de `pagetypeinfo` como seleção de faixa. Os requisitos A01/A02 da
[revisão anterior](2026-12-14-contig-range-admission-review.md) seguem abertos.

## Ordem observada na fonte, não uma medição de concorrência

- `drivers/base/memory.c:85–97,167–169` e `kernel/notifier.c:240–258,325–342`:
  no sistema em execução, o registro e a chamada usam o semáforo da cadeia
  de callbacks. Ele não cobre a operação completa sob `mem_hotplug_lock`.
- `mm/memory_hotplug.c:1517,1545–1565,1621–1666`: isolamento e drain vêm
  antes de `MEM_GOING_OFFLINE`. No sucesso, as seções já estão offline quando
  chega `MEM_OFFLINE`, mas a remoção da faixa da zona ainda vem depois.
  Na recusa após o aviso, o undo precede `MEM_CANCEL_OFFLINE`.
- `mm/memory_hotplug.c:793–805,856–866`: a associação da zona precede
  `MEM_GOING_ONLINE`; no cancelamento a remoção ocorre após o aviso.
  Assim, um indicador atualizado apenas pelos avisos não delimita todas as
  alterações. O registro também não fornece o histórico de eventos já emitidos.
- Independentemente de hotplug, `mm/page_alloc.c:2630–2649,2747–2778`
  mostra mudanças de tipo por fallback e reserva HIGHATOMIC. Um lock de
  hotplug, mesmo se disponível, não demonstraria sozinho a preservação do
  tipo entre leitura e isolamento. Nenhuma mudança dessas foi medida no Quest.

## Verificação dos arquivos existentes

`python3 quest3/contig-range-review/history.py` lê apenas os arquivos locais
de `memory-feasibility-01` e `memory-maps-20261117T101933Z`. Confere status,
comprimentos, hashes e checkpoints de boot por captura. Não combina snapshots.
Nas duas, `ZONE_MOVABLE` tinha `spanned`, `present` e `managed` iguais a zero.
Isso não descreve necessariamente o boot atual. O tipo de bloco `Movable`
nas zonas DMA e Normal é uma classificação diferente.

Para M rótulos Movable e O outros, os O separadores formam até O+1 grupos.
O menor comprimento possível do maior grupo é `ceil(M/(O+1))`; o maior é M.
Nas duas capturas, o primeiro limite foi **1 na DMA e 2 na Normal**. Em
ambas as zonas, ambos os históricos admitem ordenações com e sem sete
Movable consecutivos. Logo os totais não decidem sequer a adjacência de
rótulos, muito menos a disponibilidade de 28 MiB.

`mm/vmstat.c:1496–1525` amostra uma página por passo, pula entradas offline
ou de outra zona e imprime totais sem ordem. Mesmo uma sequência abstrata
obrigatória não eliminaria buracos físicos ou demonstraria posse.

O teste confrontou os limites com as 8.191 sequências binárias de comprimento
0 a 12. Suíte: 105 grupos aprovados, zero falhas/ignorados. Evidência privada:
`private-diagnostics/contig-range-history-01/`. Sem ADB, alocação ou novo guard.

Próxima decisão: priorizar uma interface que selecione e conceda a faixa
internamente, com contrato de retenção e devolução. Mais contadores ou outro
snapshot não resolvem a sincronização do seletor externo. Não há destino
retido nem autorização de nova tentativa por este resultado.
