# Ensaio buddy 02: sete concessões não adjacentes, devolvidas

## Resultado conhecido no Quest

Sob o guard novo do intento 02, release/config e SHA bruto exato do DT
coincidiram no preflight. O runner transferiu apenas o módulo revisado, conferiu
comprimento/hash, fez **uma inserção** e leu o report canônico. Resultado:
`noncontiguous-released`, erro `-28` (`ENOSPC` na checagem de geometria).
O caminho de geometria só é atingido após obter os **sete** blocos de ordem 10,
mas sua união não formou a faixa contígua de 28 MiB exigida.

O core devolveu os blocos próprios por cada handle original, sem pedido
adicional. O report indica fase `REFUSED`, **zero blocos retidos, sem
self-reference**; o runner concluiu unload normal com refcount/report guardados,
confirmou ausência do módulo, removeu apenas arquivo e diretório temporários
próprios e fez o checkpoint final de boot. O journal registra 22 completions
conhecidos, uma inserção e uma remoção; as respostas foram reprocessadas
offline contra seus tokens e hashes.

**Detalhe de semântica:** `released=0` no report do wrapper se refere somente
à liberação no ramo de *fit* bem-sucedido; **não** indica retenção no ramo de
recusa. Neste, `q3_buddy_fit_acquire` faz o unwind de todos os seus handles;
fase 3, `held_blocks=0`, `pinned=0` e o unload concluído são as verificações
pertinentes. Não se mediram endereços/PFNs livres nem se concluiu nada sobre
reservas de terceiros.

## Consequência

A experiência **não demonstrou** um destino Image contíguo. Não foi mantida
memória para payload, não houve staging, modificação de drivers, reset, flash
ou handoff, e BusyBox **não** iniciou no Quest. O guard 02 foi consumido: não
reexecutar este intento, não ampliar tamanho e não usar um número de endereço
como substituto de concessão do allocator.

Qualquer próxima estratégia de destino precisa de revisão separada de posse,
contiguidade e lifetime (inclusive initrd/DT), além dos gates pendentes de
cache, DMA/SMMU/firmware/watchdog, entrada ARM64 e logs recuperáveis. Não
transformar o NULL CMA anterior nem o resultado buddy em permissão para
retentar/escalar. Nenhuma outra operação no Quest foi iniciada depois da
conclusão deste ensaio.

Evidência privada: `private-diagnostics/buddy-imagefit-live-02/`, guard
`private-diagnostics/buddy-imagefit-live-authorization-02.json`. Identificadores
de boot, serial, attempt, capabilities e dados do aparelho não são publicados
no relatório. Sem commit ou push.
