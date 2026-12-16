# Envelope de efeitos — modelo aritmético host separado

Implementado `quest3/layout-review/cache_effect_envelope.py`, sem I/O,
consultas de CPU, mappings, acesso físico ou manutenção de cache. Não é fonte
de candidato nem preflight operacional. Draft v2 não adotado; contrato v1 e
verificadores ELF/imports inalterados.

## Checagens

Inputs: uma única extensão declarada, pedido, passo S, granule G e tupla
opcional de tamanhos de linha **sintéticos**. Hipótese de efeito: cada endereço
do loop atua sobre a linha alinhada L que o contém. Não modela todos os efeitos
arquiteturais, erratas ou DMA.

- Uint64 estritos, sem bool/narrowing/wrap; S/G potências de dois compatíveis.
- Domínio limitado a 32 entradas, imutável, sem duplicatas; S <= L <= G,
  com alinhamentos compatíveis.
- Perfil 16/32/64/128/256: não é allowlist de hardware.
- Intervalo de passos por S e envelope de efeitos por G, separados.
- Envelope G dentro de uma única extensão declarada, inclusive bordas.
- Overflow de ends/arredondamentos recusado; adjacência não agrega posse.
- Pedido vazio: NOOP aritmético, sem call/barreira/publicação alegada.

Pedidos grandes não enumeram endereços: custo constante de intervalos mais
análise da tupla limitada. Testes enumeram apenas domínios pequenos.

## Limites

`arithmetic_status=PASS` significa containment condicional; `domain_status=PASS`
significa compatibilidade dos tamanhos declarados, não descoberta de hardware.
Sem tupla, domínio PENDING. Global sempre PENDING/REJECT, mesmo com checks
locais aprovados. Nenhum input promove geometry_verified, ownership, lifetime,
autorização ou cache a true.

O `review_range()` antigo continua limitado à linha fornecida; seus resultados
não foram reinterpretados. Uma ABI real requer evidência versionada de
caller/corpo/build e contexto. Não existe dispatcher runtime neste modelo.

## Testes executados

- Pedido cujo intervalo S cabe mas envelope G atinge bytes fora da extensão.
- G<S, tipos/domínios inválidos, duplicatas, bordas e overflow.
- Zero length e pedido de 2^56 passos hipotéticos sem enumeração.
- **4.185 casos pequenos** com enumeração independente de efeitos por L e
  cobertura de todas as linhas necessárias.
- **2.000 casos aleatórios determinísticos** de extents/pedidos e bordas.

Suíte completa: **70 grupos aprovados, zero falhas/ignorados**. Não são testes
de manutenção real, CPU ou boot.

## Estado

Parte matemática do draft modelada; G real, operação/erratas, ordem de locks,
contexto e lifetime continuam pendentes. B0 PENDING; ~40% subjetivo.
Próximo gate offline: revisar relação entre informações públicas de cache,
envelope G e operações possíveis, sem inventar limite de hardware.

Evidências: `private-diagnostics/cache-effect-envelope-host-01/`.
Sem candidato/build/Quest ou novo commit/push nesta etapa.
