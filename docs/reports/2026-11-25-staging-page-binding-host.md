# Binding host: config, staging e envelope por páginas

Implementados `quest3/layout-review/staging_page_binding.py` e seu teste.
Perfil `q3-staging-page-binding-host-v1`, composição pura sem I/O, helper,
allocators, operações DMA/cache, resolução de símbolos ou loader.
Continua o [modelo por páginas](2026-11-25-cache-page-envelope-host.md).

## Vínculo explícito

Inputs incluem bytes imutáveis de config, página declarada separada do buffer
de streaming e os mesmos inputs/recursos/eventos do binding de staging existente.
O parser limitado a 1 MiB verifica somente os três seletores ARM64 de página
e ARM64_PAGE_SHIFT: campos explícitos, únicos, booleanos, exatamente um seletor
ativo e shift correspondente. Não é parser completo de Kconfig, prova de build
ou autenticação da config. O hash identifica apenas os bytes fornecidos.

Página declarada divergente da config é erro, inclusive quando igual ao buffer.
Configs coerentes de 16/64 KiB ficam PENDING sem executar a composição: layout
e timeline atuais são fixados em 4 KiB. Não reinterpretar esses modelos para
outra página silenciosamente.

Para 4 KiB, reutiliza-se sem alterações o binding de layout/fases/cache:

- Seis recursos, com payloads exatamente ligados ao layout retornado fictício,
  RAM/reservas declaradas e timeline única validada pelo modelo anterior.
- Envelope da faixa requerida de cada recurso.
- Envelope de **cada** evento PoC, sem substituir os eventos por ranges maiores.
- Passo, página e buffer em campos separados; nenhuma inferência entre eles.
- Prefixos/falhas não viram trace completo; eventos após incerteza são recusados.

O modelo anterior exige claims de publicação após global-shutdown. Esta
composição preserva essa hipótese sintética; **não** importa a hipótese distinta
de seção pré-shutdown sob lock de hotplug nem aprova aquele contexto.

## Domínio das coordenadas

São analisados rótulos numéricos de PA fornecidos por fixtures. Não existe
conversão para VA de operação de cache, mapping verificado, alias proof ou pin.
Uma página numérica contida em uma extensão não significa RAM adquirida.
I-cache continua no ledger anterior; seus efeitos por página não são avaliados
por esta nova camada (`icache_effects_evaluated=False`).

`arithmetic_bindings_match` indica apenas containment condicional; descrição
completa exige timeline completa e domínio de linhas declarado compatível.
Domínio ausente fica PENDING, mesmo com intervalos aritmeticamente válidos.
Global somente PENDING/REJECT. Config, página, geometria, mapping, lifetime,
ownership, autorização e publicação física não são promovidos a evidência.

Não altera contrato/ABI v1, draft v2 ou verificadores ELF/imports existentes.

## Regressões executadas

- Seletores/shift exatos; faltas, duplicatas, conflito, tipo/limites inválidos.
- Config stock preparada lida no host com hash conhecido; sem inferir equivalência
  integral ao binário stock nem medição de runtime.
- Caso completo trim3/initrd do binding anterior com DT/recursos sintéticos:
  página **4 KiB**, buffer **64 KiB**, mesma timeline.
- Trocar página por tamanho do buffer é recusado.
- Reconstrução completa com buffer 4 KiB excede MAX_STEPS=2048 e é recusada,
  não validada por extrapolação do caso 64 KiB.
- Substituição de IDs/recursos/contexto, extent parcial, domínio inválido,
  publicação antes do shutdown, prefixos e continuação após timeout.
- Corpo de código menor que uma página: envelope dentro da extensão inteira
  declarada, sem alegar validade do mapping.

Suíte completa: **72 grupos aprovados, zero falhas/ignorados**.
Nenhum teste de cache/CPU no aparelho.

## Estado e próximo gate

Hipótese aritmética ligada à configuração e aos recursos declarados.
Ainda faltam relação PA↔VA/atributos e contexto de CPU que permitam aplicar
essa hipótese a uma operação real, além de erratas e retenção do caller.
Próximo gate offline: especificar as obrigações de mapping/aliases sem tratá-las
como fatos verificáveis por um simples registro de endereço.

B0 PENDING; progresso ~40% subjetivo. Sem candidato/build/Quest, commit ou push.
Evidência: `private-diagnostics/staging-page-binding-host-01/`.
