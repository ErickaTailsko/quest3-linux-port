# Binding temporal de staging — lacuna de contexto exposta

Implementados `quest3/layout-review/staging_temporal_binding.py` e seu teste.
Perfil separado `q3-staging-temporal-binding-host-v1`. Não altera o
[modelo estático](2026-11-26-staging-mapping-binding-host.md) nem o
[modelo temporal básico](2026-11-26-mapping-temporal-review-host.md).
Sem observer, dispatcher, PTEs, mapping criado, writer ou operação no Quest.

## Derivação a partir da mesma timeline

- Seis descrições iniciais são premissas do snapshot declarado, não observações.
- Cada escrita/PoC já ligado a projeções gera um uso do recurso no índice
  original da timeline. Nenhum intervalo ou evento é deslocado para passar.
- `irreversible-boundary` e `global-shutdown` geram fronteiras de revisão de
  contexto. Não afirmam mudança física de PTEs.
- Incertezas de fase geram freeze; restart vira observation-gap. Falhas
  mapping-changed/handle-lost têm escopo conservador desconhecido.
- Fim/erro conhecido de descrição não autoriza execução ou cleanup.

O relatório preserva origins por índice e aponta a origem do primeiro evento
recusado. Metadata derivada nunca é despachada como comando.

## Notas opcionais: somente invalidar

Até 128 `Note(before_step, event)` imutáveis, ordenadas e no contexto exato,
podem acrescentar mudanças/incertezas antes de um índice ou no fim da entrada.
Não aceitam describe/use/finish, rebaseline, ponte, restore ou snapshot novo.
O limite de 2.048 eventos temporais derivados é mantido; excesso é recusado.

Notas são alegações adicionais, não um monitor ou observações completas.
Uma nota de faixa declarada disjunta pode ser aritmeticamente compatível sem
provar domínio/ausência de efeitos reais. Notas posteriores a freeze são recusadas.

## Resultado importante

O caso completo que passa na camada estática é **REJECT nesta composição**:
o primeiro uso PoC/maintenance pós-fronteiras tenta reutilizar evidência que
está em CONTEXT_REVIEW_REQUIRED.

Isso identifica uma lacuna no argumento de continuidade. **Não demonstra que
os mappings foram destruídos nem que o boot é impossível.** O resultado
estático continua válido apenas no seu escopo aritmético original.

Prefixos anteriores às fronteiras podem ter consistência temporal declarada
e resultado PENDING. Prefixos até a fronteira ficam CONTEXT_REVIEW_REQUIRED.
Timeout ao final de um prefixo fica FROZEN_UNKNOWN, sem descrição completa.
Retirar global-shutdown da timeline falha no binding estático, não cria
aprovação por omissão.

Não há input booleano para afirmar uma ponte de contexto. Este perfil não
pode estabelecer descrição completa temporal (`full_fixture_description=False`).
Mapping, continuidade, observação completa, ordem observada, lifetime,
ownership, cache físico e admissão operacional permanecem não verificados.

Perda de observador/transporte nos modelos anteriores não é reinterpretada
como evidência de um monitor de mappings; nenhum monitor desse tipo existe.
As fronteiras e incertezas derivadas têm escopo descrito acima, não exaustivo.

## Regressões executadas

- Descrição estática completa versus recusa temporal no índice original de PoC.
- Mesmo resultado no caso trim3 com buffer 64 KiB/página 4 KiB.
- Prefixos e fronteira sem uso; mudança intersectante; freeze de escopo incerto.
- Notas fora de ordem/contexto/limites ou tentando redescrever/restaurar.
- Timeout, nota posterior a freeze, evento de staging após timeout.
- Omissão da fronteira e trace completo 4 KiB-buffer continuam recusados.
- Replay das views não restaura continuidade.

Suíte completa: **76 grupos aprovados, zero falhas/ignorados**. As rejeições
esperadas acima são controles negativos aprovados, não aprovação de boot.

## Disposição e próximo gate

B0 PENDING. Não “consertar” o cenário adicionando claims de ponte.
Próximo gate offline: especificar quais garantias de fonte/arquitetura/lifetime
seriam necessárias entre a última escrita, shutdown e manutenção, distinguindo
as que podem ser revistas no host das que exigem recursos reais autorizados.

Sem candidato/build/Quest ou commit/push novo; progresso ~40% subjetivo.
Evidência: `private-diagnostics/staging-temporal-binding-host-01/`.
