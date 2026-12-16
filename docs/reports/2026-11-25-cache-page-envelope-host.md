# Envelope por páginas — hipótese aritmética host

Implementados `quest3/layout-review/cache_page_envelope.py` e seu teste.
Perfil separado `q3-cache-page-envelope-host-v1`; não amplia o modelo S/G
anterior, não adota ABI v2 nem modifica verificadores ELF/imports.
Continua a [revisão DMA sync](2026-11-25-dma-sync-not-generic-flush-review.md).

## Hipótese e limites

O modelo recebe números sintéticos: uma extensão inteira declarada, pedido,
passo S, página P e domínio opcional de linhas L. Assume efeitos alinhados L
com S dividindo L e L dividindo P. Essas relações não são descobertas no hardware.

- P no perfil sintético 4/16/64 KiB, S em 16/32/64/128/256 bytes.
- Extensão inteira começa e termina em fronteiras P; uma subfaixa alinhada não
  substitui a propriedade declarada de todas as páginas.
- Intervalo de passos por S, envelope por P e contagens separados.
- O envelope deve caber na única extensão: não agregar recurso adjacente.
- Uint64 estrito, overflow recusado, domínio imutável/único limitado a 32 itens.
- Pedido zero é NOOP sem interpretação do ponteiro ou claim de publicação,
  após validações da extensão/geometria; geometria inválida não é perdoada.
- Pedidos enormes não enumeram páginas/endereços.

O tamanho de página é input, não leitura da config/runtime. Este perfil não
promove P a tamanho de linha de cache nem usa P como passo automaticamente.
`page_boundary_contract_verified`, `page_size_verified`, `geometry_verified`,
`mapping_verified`, ownership/lifetime/cache/autorização permanecem falsos.

`arithmetic_status=PASS` só significa containment sob as hipóteses. O domínio
não fornecido fica PENDING; uma tupla compatível só recebe PASS local de
compatibilidade. **Global sempre PENDING/REJECT**, nunca admissão operacional.

O contrato DMA documentado de bordas por página motiva a hipótese; não comprova
que o leaf manual ou seu contexto tenham aquele contrato. Não há chamadas DMA,
CPU, allocator ou manutenção, nem corpo de helper/caller candidato.

## Testes executados

**525 combinações enumeradas** de páginas/passos/bordas/tamanhos confrontam
efeitos hipotéticos por L e cobertura de linhas; **2.000 casos aleatórios**
usam um oráculo independente de números de primeira/última página.

Negativos: extensão parcial, página adjacente, tipo/bool inválido, S/P/domain
incompatíveis, duplicatas, limites e overflow de request/extent/arredondamento.
Incluem NOOP, pedido com 2^56 passos/2^48 páginas e demonstração de que o modelo
S/G anterior continua PENDING para granule de 4 KiB.

Suíte completa: **71 grupos aprovados, zero falhas/ignorados**.
Não houve teste de cache físico, mapping, hotplug ou boot.

## Próximo gate

Vincular a hipótese de bordas à configuração e aos recursos declarados nos
modelos de staging, sem confundir o tamanho de página com o buffer de streaming
de 64 KiB e sem promover claims a propriedade real.

B0 PENDING; operação/erratas/contexto e evidência arquitetural seguem abertos.
Sem candidato/build/Quest ou commit/push novo. Progresso ~40% subjetivo.
Evidência: `private-diagnostics/cache-page-envelope-host-01/`.
