# Duas recusas NULL — causa delimitada, não identificada retrospectivamente

## Conclusão da verificação

**Não há evidência suficiente para atribuir os dois NULL a uma causa interna
única.** Os módulos observaram a saída pública de cma_alloc, não seu errno
interno, candidatos do bitmap ou contadores de isolamento/migração.

A revisão encontrou um ponto operacional importante: **__GFP_NORETRY seleciona
MIGRATE_ASYNC nesta fonte**, além de restringir retries. Os ensaios não mediram
a capacidade máxima do pool com migração síncrona. Não se deve concluir que
o pool tenha apenas 2 MiB utilizáveis ou que reduzir novamente o Image resolverá.

Nenhum comando novo no Quest ou nova tentativa foi feito nesta análise.

## Evidência efetivamente conferida

Journals e frames locais dos três ensaios:

| Pedido | Resultado | Tempo da chamada alloc |
|---|---|---|
| 2 MiB / 512 páginas | Faixa adquirida e devolvida | 1.856.511 ns |
| 31,25 MiB / 8.000 páginas | NULL | 951.355 ns |
| 28 MiB / 7.168 páginas | NULL | 300.885 ns |

Os três usaram **mesmo boot, dispositivo selecionado, config e hash bruto do DT**.
Cada um confirmou identidade default-CMA; as duas recusas têm alloc_calls=1,
acquired=false, release_calls=0, held=false e pinned=false. Unload/cleanup
foram confirmados. Identificadores privados não são publicados.

Código dos módulos de 31,25 e 28 MiB, após comparação de nomes, constantes
de tamanho e comentários, é o mesmo. As inspeções ARM64 já arquivadas confirmam
count, align=9 e GFP=0x12cc0 nos call sites. Não foi encontrada troca acidental
de unidade/alinhamento ou falha do runner/CFI em lugar da chamada ao allocator.
Isso não é prova integral de equivalência do binário stock com a fonte local.

O campo error=0 vem do estado do **módulo**, não de cma_alloc/ACR: no caminho
NULL o código simplesmente desfaz o self-pin. Não significa que o allocator
interno tenha retornado sucesso.

## Caminhos fonte que podem produzir o mesmo NULL

Fonte local revisada `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`:

1. `mm/cma.c:454–471`: área não inicializada, bitmap/count ausentes ou pedido
   maior que a capacidade interna. O sucesso de 2 MiB no mesmo boot pesa contra
   uma área permanentemente inativa; a identidade por descritor não mede os
   campos privados cma->count/bitmap, portanto não transformar isso em prova
   independente do estado interno a cada instante.
2. `mm/cma.c:477–505`: não existe janela de bits zero que satisfaça count/align.
   Bits ocupados podem representar aquisições CMA concorrentes. Isso é diferente
   de páginas de uso buddy/MOVABLE que o CMA tentaria migrar.
3. `mm/cma.c:514–536`: há candidato de bitmap, mas alloc_contig_range falha.
   Pode haver falha de isolamento, migração, teste de páginas ou outro erro.
   O bitmap temporariamente marcado é desfeito antes da devolução de NULL.

O relatório dos nossos módulos é compatível com os três caminhos e não contém
o ret/failed_pfn ou cma_alloc_info. O tempo curto não separa esses casos.
Não foi encontrada causa retrospectiva nas capturas históricas de kernel-log
existentes; elas não são logs completos e contemporâneos desses intentos.

### NORETRY modifica a migração, não somente a espera

- `mm/page_alloc.c:8872`: mode = NORETRY ? MIGRATE_ASYNC : MIGRATE_SYNC.
- `mm/page_alloc.c:8781–8782`: migração contígua assíncrona reduz max_tries a 1.
- `mm/page_alloc.c:8927–8929`: com NORETRY, -EBUSY na migração sai antes do
  caminho posterior de teste/retirada de páginas.
- `mm/migrate.c:1018–1020`: async não espera o lock da página nesse caminho.
- `mm/migrate.c:1041–1055`: writeback pode produzir -EBUSY em modo não síncrono.
- `mm/cma.c:544–551`: mesmo com NORETRY, pode haver avanço para outro candidato
  interno. Uma chamada externa não significa uma única tentativa interna.

São mecanismos que **podem** explicar recusas sob concorrência; não se observou
qual ocorreu no Quest. NÃO remover NORETRY automaticamente: migração síncrona
altera risco de bloqueio/latência/impacto e exigiria outro escopo.

### Três posições não são três alternativas independentes

Para o pool nominal de 32 MiB, base alinhada e granularidade do modelo:
28 MiB têm janelas relativas [0,28), [2,30) e [4,32) MiB.
Todas compartilham **[4,28) MiB, 24 MiB centrais**. Uma única página ocupada
no bitmap nessa interseção bastaria para bloquear as três janelas; uma página
que não consiga migrar nessa região também pode inviabilizá-las.

Isso explica por que diminuir de 31,25 para 28 MiB não garante mudar o resultado.
Não prova que essa página exista ou que o maior chunk livre seja menor que
28 MiB. Não se selecionou PA nem se leu bitmap.

## Por que os dados atuais não fecham a causa

O próprio cma_alloc não devolve errno ao caller: devolve página ou NULL.
Sua mensagem genérica com ret está sob !__GFP_NOWARN (`mm/cma.c:569–573`),
e os ensaios usam NOWARN. Algumas mensagens mais internas podem existir, mas
ausência de mensagem não comprova “bitmap cheio” ou exclui migração.

Config stock já capturado: CMA_SYSFS, CMA_DEBUG e DEBUG_FS desabilitados.
Não assumir maxchunk/bitmap por debugfs; não montar/alterar o stock para obtê-los.
Contadores globais CmaFree não identificam ocupação do default-CMA e páginas
MOVABLE podem ser recuperáveis por migração.

O evento fonte `cma_alloc_info` contém contadores de falhas de isolamento/
migração/teste, e `cma_alloc_busy_retry` mostra avanço por EBUSY.
Esses eventos **não foram capturados nos intentos**. Mesmo info com contadores
zero não prova sozinho bitmap cheio: há saídas antecipadas e outros erros
que não incrementam cada contador. O evento não fornece todo ret interno.

## Próximo diagnóstico tecnicamente útil, ainda não executado

Revisão do symvers stock fornecido confirma APIs exportadas de enumeração e
registro de tracepoints (`for_each_kernel_tracepoint`, `tracepoint_probe_register`,
`tracepoint_probe_unregister`). Isso abre uma hipótese de observador tipado por
API pública **sem kprobe/kallsyms ou struct cma privada**, não uma aprovação.
Os tracepoints cma_* comuns não estão individualmente exportados nesse symvers;
não inventar importação direta deles.

Antes de implementar/carregar observador: rever enumeração/nome exato, ABI e
CFI dos callbacks, contexts/concorrência, buffer core limitado, ausência de
alocações/locks bloqueantes no callback, filtro por intento/task e limpeza com
sincronização de callbacks antes de unload. Não observar indiscriminadamente
ou publicar PFNs/endereço de consumidores. Hooks Android start/finish exportados
sozinhos não expõem a causa/ret da recusa.

Um observador passivo pode só registrar eventos futuros e talvez nunca veja um
pedido comparável. Para reproduzir a recusa com telemetria seria necessário
**novo ensaio explicitamente autorizado**, não retry dos guards consumidos.
Ainda assim, a telemetria padrão pode apenas delimitar o ramo; errno interno
completo não é garantido sem evidência adicional segura.

Resultado desta análise: erro de tamanho/alinhamento/parsing não encontrado;
**ocupação da janela ou falha de isolamento/migração permanecem não distinguíveis**.
Nenhuma causa exata foi inventada, nenhuma proteção/flag foi removida.
90 grupos existentes mantidos; esta revisão não cria grupo host ou validação
nova de hardware. Sem commit/push.
