# Invalidação temporal — modelo host de estados de revisão

Implementados `quest3/layout-review/mapping_temporal_review.py` e seu teste.
Perfil separado `q3-mapping-temporal-review-host-v1`, baseado no
[draft documental](2026-11-26-mapping-temporal-invalidation-contract.md).
Sem observer/dispatcher, journal, clocks confiáveis, recovery, mappings ou
comandos de dispositivo. Não altera controlador ou binding estático existente.

## Entrada e regras

Tuplas imutáveis de até 16 recursos sintéticos não sobrepostos e 2.048 eventos,
num único contexto boot/attempt/snapshot de labels distintos. IDs e ranges
uint64 são validados; eventos não são instruções a executar.

- `describe` aceita uma única descrição por recurso; não há restore/rebaseline.
- `use-described` só aceita o estado DESCRIBED daquele recurso.
- Mudança declarada marca o pacote de evidência STALE_DECLARED: por recurso,
  faixa PA intersectante ou global. A invalidação vale para todos os aliases
  daquele recurso, não só para um nome de VA.
- Escopo desconhecido ou conclusão/observação incerta congela **todos** os
  recursos e termina a sequência de revisão, conservadoramente.
- Fronteira shutdown/regime de tradução exige CONTEXT_REVIEW_REQUIRED, sem
  ponte automática para uso posterior. Não significa PTEs fisicamente destruídos.
- Fim de descrição é terminal; eventos seguintes, incluindo consultas, cleanup,
  retry ou rebaseline alegados, são recusados.

Mudança de conteúdo invalida o pacote de evidência/publicação, sem afirmar
que a tradução mudou. Mudança CPU-domain precisa de escopo global ou unknown.
Faixa declarada disjunta pode deixar estados inalterados **aritmeticamente**;
isso não comprova que o escopo/dependências reais sejam conhecidos.

Os estados são PREFIX_ONLY/UNDESCRIBED, DESCRIBED, STALE_DECLARED,
CONTEXT_REVIEW_REQUIRED, FROZEN_UNKNOWN e TERMINAL. O último indica encerramento
da revisão; os estados individuais são preservados no relatório.

## Resultados não são prova temporal

Global somente PENDING/REJECT. `trace_consistent=True` significa ordem
internamente compatível dos eventos fornecidos, não uma história observada.
Mesmo uma timeline sem mudanças pode ter omitido alterações reais.

`mapping_continuity_verified`, `observation_complete_verified`,
`event_order_observed`, `mapping_verified`, `alias_inventory_complete`,
lifetime, cache, ownership e runtime admission continuam falsos.
`state_is_hardware_state=False` em todos os resultados.

Repetir registros ou substituir coerentemente todos os snapshot_ids ainda
produz somente PENDING. FROZEN/terminal não significa término de trabalho
remoto, liberação de recurso ou autorização de cleanup. Nada é despachado.

## Regressões executadas

- Uso antes de descrição, após stale/context boundary e após finish.
- Cada mudança suportada, release/reuso e tentativa de redescrever.
- Alias-change intersectante e evento sem ID que alcança um recurso por PA.
- Todos os tipos de incerteza, seguidos de uso/consulta/cleanup/retry/rebaseline.
- Congelamento global mesmo quando incerteza cita um único recurso.
- Contextos misturados, tipos/bool, duplicatas, overlap, limites/overflow.
- Replay e substituição coerente do snapshot sem prova de continuidade.
- **2.000 casos aleatórios determinísticos** de interseção, com oráculo
  independente para os estados esperados de dois recursos.

Suíte completa: **75 grupos aprovados, zero falhas/ignorados**.

## Próximo gate

Ligar essa revisão aos índices da timeline de staging sem inventar eventos
observados ou remover a fronteira de shutdown para obter um resultado positivo.
O binding estático que descreve publicação pós-shutdown não demonstra por si
só a ponte de contexto; a nova camada ainda não foi composta com ele.

B0 PENDING; progresso ~40% subjetivo. Sem candidato/build/Quest, commit ou push.
Evidência: `private-diagnostics/mapping-temporal-review-host-01/`.
