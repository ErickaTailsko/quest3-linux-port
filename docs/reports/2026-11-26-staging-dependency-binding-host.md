# Dependências ligadas às origens de staging — resultados independentes

Implementados `quest3/layout-review/staging_dependency_binding.py` e seu teste.
Perfil `q3-staging-dependency-binding-host-v1`, compondo
[lifetime declarado](2026-11-26-dependency-lifetime-host.md) e
[contexto temporal](2026-11-26-staging-temporal-binding-host.md).
Sem novos eventos de hardware, observer, ref pinning, writer ou comandos.

## Requisitos derivados, não acessos descobertos

O grafo/raízes/conjuntos são fornecidos explicitamente e ligados aos mesmos
seis registros de recursos. Os usos derivam dos índices da timeline original:

- Cada escrita/PoC já projetado exige as raízes de último VA e o nó do recurso.
- Final-clean exige as raízes do caller.
- Entry-described exige essas raízes ainda no label last-va e depois os seis
  recursos no label physical-entry, antes do fim da descrição.

São requisitos conservadores do perfil, não inventário extraído do machine code.
Não provam que um símbolo C chamado caller acesse exatamente esses objetos,
nem que não haja logging/instrumentação/callbacks adicionais.
As fases são labels de revisão, não estados observados de CPU/MMU.

Nenhum marcador de último uso é inferido da última escrita, do último PoC ou da
entrada descrita. `last_use_markers_inferred=False`. Não assumir fim de todos
os acessos C apenas porque a timeline terminou.

## Notas somente restritivas

Até 128 DependencyNote, ordenadas antes de índices/EOF, podem declarar perda,
mudança, marcador final explícito de um nó, retorno de init ou incerteza.
Não aceitam novos usos, restore/rebaseline ou release.
O snapshot/contexto e a fase dos eventos são ligados pela composição, não
escolhidos para mudar o significado de um evento no meio da timeline.

Notas de contexto usam o perfil anterior, separado. Mudança de mapping nessa
camada não vira automaticamente prova de lifecycle de um nó do grafo.
Os resultados permanecem separados e nenhuma coerência local supera REJECT.
O limite de 2.048 eventos de lifetime derivados é mantido; excesso é recusado.

## Resultado do cenário completo

O caso sintético completo mantém:

- Camada estática: descrição aritmética completa no escopo original.
- Camada de lifetime: sequência declarada pode ser coerente/PENDING.
- Camada de contexto: **REJECT por uso pós-fronteiras sem ponte demonstrada**.
- Resultado composto: **REJECT**.

Isso não comprova perda real de mappings nem impossibilidade de boot.
Impede usar o novo grafo como justificativa para suprimir a lacuna anterior.
Não há input de ponte/aprovação nem saída global PASS.

Origem do primeiro uso de lifetime recusado é preservada por step/source/node.
Perder stack/SCS/provider/tabelas invalida consumidores declarados; fechar
caller antes de final-clean causa recusa ali, não autorização de liberação.

Mapping/continuidade reais, último uso observado, inventário completo de
dependências, refs, ownership, cache e admissão operacional seguem falsos.
Não altera contrato do leaf, ABI, verificadores existentes ou loader.

## Regressões executadas

- Full trace com lifetime PENDING e contexto REJECT, inclusive trim3 com buffer
  64 KiB/página 4 KiB; replay continua sem prova real.
- Prefixo consistente com flags reais falsas; nota de contexto que preserva
  lifetime declarado não pode apagar a rejeição da outra camada.
- Perda de stack/SCS/provider/tabelas e marcador final antecipado do caller.
- Unknown/freeze e nota posterior, tuple/tipo/ordem/limite inválidos.
- Grafo reduzido para omitir dependências, IDs/conjuntos incompatíveis.
- Orçamento de eventos derivados excedido sem ampliar limites.
- Trace completo 4 KiB-buffer continua recusado; nenhuma extrapolação do caso
  64 KiB ou execução de operações descritas.

Suíte completa: **79 grupos aprovados, zero falhas/ignorados**.

## Próximo gate

Consolidar lacunas por obrigação: quais possuem evidência fonte/ELF suficiente
para revisão offline e quais continuam exigindo recursos, mappings, isolamento
ou execução real sob autorização específica. Não tentar fechar essas lacunas
adicionando mais labels/assinaturas ou reduzindo o grafo para obter PENDING.

B0 PENDING; progresso ~40% subjetivo. Sem candidato/build/Quest ou commit/push.
Evidência: `private-diagnostics/staging-dependency-binding-host-01/`.
