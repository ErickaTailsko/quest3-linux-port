# Binding host de staging e projeções estáticas

Implementados `quest3/layout-review/staging_mapping_binding.py` e seu teste.
Perfil `q3-staging-mapping-binding-host-v1`, sem I/O, mappings, consulta de PTEs,
writer, APIs DMA/cache, candidato ou mudança no loader.
Continua o [modelo de projeção](2026-11-25-mapping-projection-host.md).

## O que é ligado

Uma tupla imutável de seis `View`, exatamente pelos allocation_ids dos recursos,
declara para cada um alias/base VA de escrita, alias/base VA de manutenção e
segmentos sintéticos. Todos possuem o mesmo snapshot_id declarado, distinto
dos labels boot/attempt. IDs são dados de consistência, não recibos de lifetime.

A composição reaproveita, sem alterar, o binding config/layout/páginas/timeline:

- Duas projeções da faixa requerida por recurso (12 no total).
- Faixas de escrita de payload derivadas de copy/zero-complete, sem adicionar
  claims independentes de escrita do payload.
- Escritas de código/tabelas e cada claim PoC nos índices da mesma timeline.
- Alias de escrita declarado RW em todo o envelope; manutenção no perfil
  Normal-WB/inner do modelo anterior.
- Recusa de colisões VA entre recursos, além das inconsistências intra-recurso
  já verificadas no modelo de projeção.

As bases VA são rótulos fornecidos, não endereços obtidos no Quest.
Faixas não são ampliadas/reordenadas para conseguir aprovação; nenhum evento
é despachado. Não valida ou cria o mapping do buffer de streaming.

## Snapshot único não prova continuidade

Esta é uma hipótese estática aplicada a vários índices da timeline. Não é
prova de que os mappings existiam em cada fase ou permaneceram válidos entre
escrita, shutdown, manutenção e uso. `mapping_continuity_verified=False`.

Snapshot_id divergente entre registros é recusado, mas uma coleção adulterada
com labels iguais pode continuar coerente: não há autenticação/observação real
implícita no label. Não mesclar fotografias temporais nem modelar troca de
permissões como se fosse um único estado. Transições de permissões não são
suportadas; execução/I-cache permanecem fora deste perfil de views estáticas.

O binding anterior exige publicação descrita após global-shutdown. A nova camada
não importa uma garantia pré-shutdown de hotplug nem torna esse contexto real
aprovado. Prefixos e falhas não são promovidos a trace completo.

## Resultados

`static_projection_matches` verifica consistência de labels, envelopes e
permissões declaradas. `full_fixture_description` também exige a descrição
completa do binding anterior e seu domínio de linhas. Sem domínio, pode haver
consistência aritmética parcial, nunca aprovação operacional.

Global somente PENDING/REJECT. Mapping, PTEs, inventário completo de aliases,
atributos/permissões reais, canonicalidade, lifetime, geometria, ownership,
autorização, cache físico e runtime admission continuam não verificados.
Não adota ABI v2, não altera verificadores ELF/imports nem o contrato v1.

## Regressões executadas

- Seis views exatas; ausência, extras, duplicatas, listas mutáveis, ID/recurso/
  snapshot divergente e bases VA incompatíveis.
- Alias não gravável, RX simultâneo, atributos conflitantes e faixa incompleta.
- Colisão VA entre recursos que individualmente tinham projeções coerentes.
- Replay e substituição coerente de todos os VAs ainda sem prova de mapping.
- Config/página fora do perfil, domínio ausente, prefixos, timeout e evento
  posterior à incerteza ou PoC deslocado antes do shutdown.
- Caso trim3 com página 4 KiB e buffer 64 KiB preservado. Trace completo com
  buffer 4 KiB continua recusado; limite de eventos não foi ampliado.

Suíte completa: **74 grupos aprovados, zero falhas/ignorados**.

## Estado e próximo gate

Consistência estática agora ligada aos eventos de recursos. Próximo gate
offline: especificar invalidação temporal da evidência quando mapping, recurso,
permissões, alias ou contexto de CPU mudar, sem aceitar continuidade por hash/ID.

B0 PENDING; progresso ~40% subjetivo. Sem candidato/build/Quest ou commit/push.
Evidência: `private-diagnostics/staging-mapping-binding-host-01/`.
