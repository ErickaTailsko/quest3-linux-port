# Projeção VA/PA — modelo estático host

Implementados `quest3/layout-review/mapping_projection_review.py` e seu teste.
Perfil `q3-mapping-projection-host-v1`, sem I/O, page walk, criação de mappings,
operações de cache/DMA ou código de candidato. Continuação de
[M01–M10](2026-11-25-mapping-alias-obligations.md).

## Contrato limitado

Uma extensão PA declarada, uma tupla imutável de até 64 segmentos `Projection`,
alias solicitado, VA do pedido, PA esperado, tamanho, passo e página.
Os registros são `host-fixture-only`; labels não fornecem ownership.
Todos pertencem a uma única fotografia estática de um espaço VA.

Cada segmento declara alias, bases VA/PA, tamanho, tipo de memória,
shareability e permissões. Campos/ends são validados antes da composição;
segmentos cobrem páginas inteiras e ficam dentro da única extensão PA.

Primeiro o modelo de envelope por páginas verifica containment físico
condicional. Para pedido não vazio, a projeção também exige:

- Mesmo offset dentro da página VA/PA.
- Cobertura de **todo o envelope VA**, inclusive prefixo/tail da página.
- Relação PA esperada em cada trecho, não apenas no primeiro endereço.
- Ausência de sobreposição VA ambígua no conjunto declarado.
- Atributos compatíveis para aliases físicos sobrepostos.
- Alvo Normal-WB/inner no perfil estreito; outros atributos não são aprovados
  por analogia. O modelo não decide sua segurança arquitetural geral.
- Recusa de RWX e de aliases RW/RX físicos simultâneos neste perfil estático.
  Não modela uma transição temporal de permissões nem prova W^X real.

Um VA contíguo com PA descontínua não satisfaz uma consulta de PA contígua.
É necessário segmentar consultas/contrato explicitamente, não extrapolar
virt_to_phys. Permissões e atributos aqui continuam apenas strings declaradas.

## Resultados e hipóteses não resolvidas

`projection_status=PASS` e `declared_projection_matches=True` são resultados
aritméticos locais. Domínio de linhas ausente continua PENDING no subresultado
de páginas. Global somente PENDING/REJECT, sem aprovação de helper/runtime.

Pedido vazio não consulta tradução; não oferece ownership ou publicação.
Inputs fora do perfil geométrico ficam PENDING sem promover registros a
validados. Contradições dentro do perfil retornam REJECT com motivo.

`mapping_verified`, `page_tables_verified`, `canonical_va_verified`,
`physical_address_width_verified`, `alias_inventory_complete`,
`attributes_verified`, `permissions_verified`, `page_size_verified`,
`page_boundary_contract_verified`, lifetime/cache/autorização seguem falsos.
Nem mesmo uma lista coerente prova ausência de aliases omitidos.

Os números não são pointers acessados. Não são verificadas canonicalidade,
TBI/tags, bits VA/PA reais, MMU/TLB ou presença/estabilidade de PTEs.
Não se adota ABI v2 nem altera o leaf/verificadores ou a timeline de staging.

## Testes executados

- Dois segmentos do alias principal e outro alias RO compatível.
- Base traduzível mas envelope incompleto, PA repetida/descontínua, overlap VA,
  páginas parciais, recurso extrapolado, atributos/shareability conflitantes.
- Aliases RW/RX simultâneos, RWX, campos/proveniência inválidos, uint64 overflow,
  mismatch de offsets, zero, domínio ausente e perfil não suportado.
- 2.000 pedidos aleatórios determinísticos, confrontando endpoints com um
  oráculo independente de segmentos e o tamanho total do envelope projetado.
  Não é enumeração exaustiva de cada byte.
- Pedido enorme com um único segmento: não enumera páginas ou endereços.
- Replay de registros mantém o resultado aritmético, nunca comprova lifetime.

Suíte completa: **73 grupos aprovados, zero falhas/ignorados**.

## Estado e próximo gate

Parte aritmética de M02/M03 e contradições declaradas de M04–M06 modeladas;
obrigações reais M01–M10 seguem sem aprovação. B0 PENDING.
Próximo gate host: ligar as projeções aos recursos e eventos específicos do
staging sem inventar VAs reais nem misturar fotografias de fases diferentes.

Sem candidato/build/Quest ou commit/push novo; progresso ~40% subjetivo.
Evidências: `private-diagnostics/mapping-projection-host-01/`.
