# Ensaio CMA pequeno — fontes implementados e fluxo C testado no host

**Implementação separada concluída no escopo autorizado: fontes + testes host.**
Sem build ARM64, preprocessamento de headers kernel, Kbuild/dry-run, .ko novo,
ADB, transferência, carga, aquisição real de RAM ou handoff.

Arquivos em `quest3/cma-small-allocation/`:

- `q3_cma_small.c`: módulo de ensaio separado, opt-in explícito e token de
  intento; pedido fixo 2 MiB, 512 páginas, alinhamento ordem 9.
- `Makefile`: declaração do objeto do módulo; não invocado.
- `test-small.py`: compila corpos C efetivos com APIs/objetos kernel falsos,
  warnings como erros, checagem de formatos e UBSan.
- `README.md`: contrato implementado, falhas, limites dos testes e gates futuros.

Continua o [plano do ensaio](2026-11-27-cma-small-allocation-experiment-plan.md).
Não é um novo modelo abstrato de cache nem extensão do módulo de identidade.
Não modifica leaf/ABI, loader ou controlador desarmado.

## Fluxo e retenção implementados

Setup de relatório ocorre antes de qualquer tentativa CMA. Falhas de token,
plataforma, infraestrutura, identidade ou obtenção de self-reference não
chamam o allocator. Nome/ponteiro do pool são verificados por interfaces públicas
sem ler campos privados de CMA; isso continua não sendo um pin do pool.

Uma chamada externa cma_alloc usa GFP_KERNEL | __GFP_NORETRY | __GFP_NOWARN.
NULL é registrado sem inventar errno detalhado. Page retornada é mantida com
area/count originais; só metadados de endereço são examinados, sem conteúdo.
O código chama release imediatamente, inclusive se bounds/alinhamento falharem.
Não há sleep de retenção, retry externo, buddy, zero-fill, DMA ou cache ops.

Antes da aquisição, obtém self-reference do módulo. Release true encerra held,
limpa o ponteiro de página e devolve a referência. Release false conserva
handles **core** e self-reference, sem segunda tentativa no init ou exit.
Normal unload depende de refcount do kernel; fonte exige MODULE_UNLOAD e
recusa MODULE_FORCE_UNLOAD. Exit void não é usado como veto a remoção forçada.

Falha de formatação depois de release recusado retorna sucesso de init para
evitar descarte dos handles, mas mantém módulo pinned e relatório indisponível.
Isso é um estado de falha para revisão, não resultado positivo ou recuperação.
Não há endpoint que possa disparar alocação, unpin ou release posterior.

Relatório imutável é publicado com release/acquire; leitura durante processamento
retorna EAGAIN. Repetir leitura não executa identidade/allocator novamente.
Relatório disponível ou init retornando zero não significa sucesso do ensaio.

## Regressões executadas

Corpos C extraídos são os mesmos das funções de implementação, não uma cópia
Python do algoritmo. Testes cobrem:

- Default recusado, token inválido, plataforma e falhas de setup/pin.
- Propriedades DT, nome, bounds, ponteiro antes de accessor e mudança de
  identidade; nenhuma chamada CMA em recusa.
- Count/alinhamento/GFP exatos; NULL sem release; sucesso com uma aquisição e
  uma devolução pelos handles originais.
- Faixas retornadas válidas nas bordas e inválidas/alinhamento incorreto.
- Release false com preservação de handles/core/self-reference e unload normal
  recusado pelo mock de loader; exit não emite release adicional.
- Falha negativa/overflow de formatação antes da aquisição, após devolução e
  após release false; sem init-error que perca estado residual.
- Leitura durante as APIs e leituras repetidas; flags de cache/boot falsas.
- Política explícita de chamadas/inputs e ausência de instruções/rotas proibidas.

Suíte completa: **80 grupos aprovados, zero falhas/ignorados**; um grupo novo.
Sem contagem de cenários de mock apresentada como número de testes no aparelho.

## O que ainda não foi demonstrado

Mocks sequenciais não demonstram concorrência, ordenação efetiva ARM64, locks,
refcount real, migração/reclaim, duração ou comportamento compilado do módulo.
Guards e static_asserts kernel ainda não passaram por build ARM64. Atributos
config declarados não provam PAC/BTI/CFI/SCS/LTO do futuro ELF.

CMA tem retries internos e pode bloquear: nenhuma garantia de prazo duro foi
adicionada. Host timeout futuro implica UNKNOWN e impede comandos posteriores;
não cancela a operação remota nem permite unload/delete/read automático.

Sucesso hipotético deste ensaio só observa 2 MiB adquiridos e devolvidos nesse
intento. Não demonstra capacidade de 32 MiB, retenção até handoff, ausência de
DMA, publicação de cache ou boot alternativo.

## Próximo incremento

Revisão/build **offline ARM64 separado**, se especificamente autorizado,
preservando preparação stock e registrando inputs/comandos/artefatos. Inspecionar
ABI/imports/CRCs, configuração e flags efetivas, fluxo init/exit/refcount, ELF,
retornos PAC, BTI/SCS/CFI e comportamento de erro antes de considerar implantação.
Isso não requer novo modelo de cache nem coleta genérica do aparelho.

Runner real, privilégio, conclusão inequívoca, revisão de lifetime/impacto e
execução única do artefato exato continuam escopos posteriores. Nenhum .ko
existente foi habilitado no controlador.

Evidência: `private-diagnostics/cma-small-allocation-source-host-01/`.
B0 do leaf continua PENDING; progresso global ~40% subjetivo. Avanço desta etapa
é implementação fonte do ensaio, não alocação observada. Sem commit/push.
