# Último uso e invalidação de dependências — modelo host

Implementados `quest3/layout-review/dependency_lifetime_review.py` e seu teste.
Perfil `q3-dependency-lifetime-review-host-v1`; composição do
[grafo de retenção](2026-11-26-dependency-retention-host.md) com eventos
declarados. Sem refs, handles, liberação real, observer ou comandos de dispositivo.

## Regras

Até 2.048 eventos imutáveis no contexto boot/attempt/snapshot fornecido.
Fases são labels ordenados: staging, sealed, shutdown, last-va, physical-entry.
Não são observações ou prova de que a CPU está no modo correspondente.

- Uso exige disponibilidade declarada de todo o fechamento de dependências.
- dependency-lost/changed invalida o alvo e todos os seus consumidores
  transitivos. Não invalida automaticamente um recurso não dependente no grafo
  fornecido; inventário real completo continua desconhecido.
- Último uso explícito fecha aquele nó para usos posteriores, inclusive como
  dependência de outro consumidor. Não fecha implicitamente todos os seus
  filhos, que podem ter consumidores posteriores diferentes.
- Init-return declarado invalida memória module-init e seus consumidores;
  não se pode repetir/resetar o evento para restaurar lifecycle.
- Uso com label physical-entry limita-se aos nós de publicação deste perfil.
  Não é validação da transição física, MMU ou ABI de entrada.
- Fases não podem retroceder. Finish e incerteza são terminais; não há
  queries/cleanup/retry/rebaseline após freeze.

`latest_use_claims` registra o uso mais recente alegado de cada dependência.
`last_use_markers`/`closed_nodes` registram os marcadores finais explícitos.
Nem o uso mais recente nem um marcador final provam que nenhum acesso oculto
ocorrerá depois; nenhum deles autoriza liberar memória/referências reais.

## Estados e resultados

DESCRIBED, LAST_USE_DESCRIBED, STALE_DECLARED e FROZEN_UNKNOWN são estados
da descrição, nunca estados observados do hardware. A perda de uma dependência
pode tornar stale um consumidor cujo último uso já foi descrito, sem invalidar
retroativamente a ordem de usos anteriores.

Global somente PENDING/REJECT. `trace_consistent` representa coerência interna,
não lifecycle real. Replay/substituição coerente do snapshot continua PENDING.
Release_authorized, lifetime/continuidade/inventário reais, último uso observado,
observação completa, mapping, cache, ownership e runtime admission seguem falsos.

Esta camada **não avalia compatibilidade de contexto**. Mesmo um uso com label
last-va/physical-entry aceito aritmeticamente não fecha CB01–CB10.
A [composição temporal de staging](2026-11-26-staging-temporal-binding-host.md)
continua recusando reutilização pós-fronteiras sem ponte demonstrada; o novo
resultado não a sobrepõe nem altera o modelo anterior.

## Regressões executadas

- **169 pares vítima/consumidor** da fixture, confrontados com oráculo
  independente de alcance por arestas reversas.
- Perda de stack/SCS/provider, propagação transitiva e consumidor independente.
- Uso após marcador final de nó/dependência, fases invertidas e objeto do
  kernel antigo com label physical-entry.
- Memória init ao retornar init; snapshot/contexto/tipo/eventos inválidos.
- Todos os tipos de incerteza suportados, com usos/cleanup/retry posteriores.
- Replay e substituição coerente de snapshot sem prova real.

A fixture inclui perda declarada de stack após último uso do caller e uso
posterior de recursos de publicação que não dependem dela no grafo fornecido.
É apenas teste da separação de conjuntos — não liberação permitida nem
previsão de que o kernel real deixará de usar stack nesse ponto.

Suíte completa: **78 grupos aprovados, zero falhas/ignorados**.

## Próximo gate

Vincular esses usos às origens de staging sem reduzir o grafo para contornar
consumidores faltantes e sem remover a rejeição independente de contexto.
Transitive closure real de callbacks/instrumentação, código final e handles
reais seguem ausentes.

B0 PENDING; progresso ~40% subjetivo. Sem candidato/build/Quest ou commit/push.
Evidência: `private-diagnostics/dependency-lifetime-host-01/`.
