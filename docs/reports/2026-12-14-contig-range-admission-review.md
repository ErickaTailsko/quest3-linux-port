# Após buddy não adjacente: admissão de um allocator de range

## Resultado desta etapa

Revisão **offline**, sem ADB, novo módulo, seleção de PFNs, pedido de memória,
reset ou handoff. O ensaio buddy 02 permanece concluído: sete concessões
não adjacentes, blocos devolvidos, unload/cleanup conhecidos e guard consumido.
Não há destino Image retido e BusyBox não iniciou no Quest.

A alternativa `alloc_contig_range` (ACR) é um allocator real exportado no stock,
mas **não está aprovada para implementação operacional ou execução**. Esta
revisão identifica dois gates concretos além da busca de uma faixa:

1. **Envelope de isolamento de 4 MiB**, maior que o alinhamento mínimo de
   2 MiB da Image.
2. **Lifetime de metadata e transição do migratetype** entre exame de um
   candidato e isolamento. Observar MOVABLE não protege essa transição.

Verificador offline separado em `quest3/contig-range-review/`. Valida perfil,
exports, hashes das seis fontes revisadas e geometria relativa; não recebe PFN
de dispositivo nem procura uma faixa real. Seu resultado permanece PENDING,
mesmo se todos os exports estiverem presentes numa fixture.

## Geometria que a política futura não pode ignorar

O perfil capturado tem página de 4 KiB, MAX_ORDER=11 e HugeTLB desabilitado.
Em `include/linux/pageblock-flags.h:31–52`, isso fixa pageblock_order=10:
1.024 páginas / 4 MiB. `pfn_max_align_down/up` em `mm/page_alloc.c:8721–8730`
usa o máximo de MAX_ORDER_NR_PAGES e pageblock_nr_pages, também 4 MiB.
ACR aplica esse alinhamento em start/undo (`8904–8906`, `8994–8996`).

Para o pedido conservador trim4 de 28 MiB / 7.168 páginas:

| Offset relativo em uma unidade sintética de 4 MiB | Envelope isolado | Sobras |
|---|---|---|
| 0 — início alinhado a 4 MiB | 28 MiB | Nenhuma |
| 2 MiB — ainda alinhado para Image | **32 MiB** | 2 MiB antes + 2 MiB depois |

Uma futura política pode exigir início alinhado a 4 MiB para evitar essas
sobras. Isso **não** escolhe um endereço nem prova disponibilidade. As exclusões
de CMA/reservas/holes e a validade de zona/páginas devem cobrir todo o envelope,
não apenas os bytes da Image. Outros caminhos internos podem ter efeitos
transitórios de migração/reclaim além dessa faixa; o envelope não limita todo
o impacto ou duração.

## Lifetime: o getter exportado não substitui o lock

`CONFIG_MEMORY_HOTPLUG=y` e `CONFIG_MEMORY_HOTREMOVE=y` estão na config stock.
O macro `pfn_to_online_page` (`include/linux/memory_hotplug.h:18–34`) consulta
seção online e validade naquele instante; não adquire uma referência que
impeça remoção posterior.

Em `mm/memory_hotplug.c:55–65`, `get_online_mems`/`put_online_mems` usam o
`mem_hotplug_lock`, definido estático. Na tabela de exports revisada:

| Interface | Disponibilidade normal para módulo |
|---|---|
| alloc_contig_range / free_contig_range | Exportadas por vmlinux |
| alloc_contig_pages | Ausente |
| get_online_mems / put_online_mems | Ausentes |
| mem_hotplug_lock | Ausente; storage estático na fonte |
| get_pfnblock_flags_mask / pfn_valid / mem_section | Exportadas; não são locks de lifetime |
| register/unregister_memory_notifier | Exportadas; não equivalem ao read-lock |
| __percpu_down_read | Exportada; não fornece o endereço do lock privado |

Um mutex do módulo só serializa seus próprios callers. Registrar notifier,
vetar hotplug ou substituir callback muda comportamento do sistema e precisaria
de projeto/revisão específicos; não foi implementado nem assumido como solução.
Não resolver funções/locks não exportados por kallsyms, kprobe, offsets ou
ponteiros copiados.

`stop_machine` pode proteger um snapshot limitado já revisado, mas ao retomar
os CPUs perde-se essa proteção temporal. Não executar ACR dentro do callback:
o caminho chama drain, migração e reclaim e não é um callback atômico.
Tampouco segurar `zone->lock` durante ACR: o caminho de isolamento precisa
adquirir esse mesmo spinlock. A fonte do scanner interno solta-o antes da
chamada (`mm/page_alloc.c:9077–9094`), e não estabelece para este novo módulo
um protocolo revisado de lifetime.

## Migratetype: snapshot seguido de chamada deixa uma lacuna

O contrato ACR exige range de uma zona e pageblocks com o mesmo migratetype
MOVABLE ou CMA (`mm/page_alloc.c:8838–8857`). Em
`mm/page_isolation.c:18–65`, o isolamento usa `zone->lock`, rejeita ISOLATE
preexistente e consulta `has_unmovable_pages`. O `mt` corrente é usado na
contabilização; não se guarda ali um histórico para restaurar tipos heterogêneos.
O undo restaura o **migratetype fornecido** (`67–123`, `224–240`).

Há defesa explícita contra tratar pageblock CMA como MOVABLE em
`has_unmovable_pages` (`mm/page_alloc.c:8618–8627`). Isso não transforma a
operação em um compare-and-isolate de **todos** os tipos originais.
Uma pré-leitura MOVABLE seguida de liberação do lock não prova que tipos
comuns continuem iguais até a aquisição do lock pelo isolamento. Essa é uma
obrigação do novo caller, não uma alegação de vulnerabilidade ou falha medida
do kernel stock. Não copiar o corpo privado do isolamento para tentar suprir
o contrato.

## Contrato de concessão e recusa a revisar antes de código operacional

| Gate | Evidência ainda necessária |
|---|---|
| A01 — metadata | Protocolo de lifetime para enumeração, chamada e release; não snapshot apenas |
| A02 — admissão | Tipo original homogêneo preservado na transição para isolamento e no undo |
| A03 — envelope | RAM online completa, uma zona, sem holes/reservas/pools dedicados/CMA em todo o envelope |
| A04 — seleção/impacto | Política finita própria, critérios de recusa, sem loop de novas tentativas/escalada |
| A05 — ownership | Record persistente, retorno vendor conhecido, liberação do range original apenas, retenção em dúvida |

O ABI vendor tem **cinco argumentos**, incluindo `struct acr_info *`
(`include/linux/gfp.h:656–675`). Seus contadores/err são modificados no caminho
de migração (`mm/page_alloc.c:8764–8835`); qualquer futuro caller precisaria
inicializar toda a estrutura. Não copiar um prototype upstream de quatro
argumentos. NORETRY escolhe migração assíncrona/limita alguns retries internos,
mas não estabelece deadline de parede ou ausência de efeitos transitórios.

Somente retorno **zero** concede o intervalo `[start,end)` ao caller. Não
liberar esse intervalo após retorno de erro, nem porque um snapshot indicou
páginas livres. `free_contig_range` tem retorno **void**
(`mm/page_alloc.c:9104–9116`): não inventar confirmação booleana. Concessões
buddy usam seus próprios handles/ordens, não esse par de release.

Nem A01–A05 fechados, sozinhos, demonstrariam staging/cache, quiescência
DMA/SMMU/firmware/watchdog, entrada ARM64 ou logs. Aqui não há código chamador
do allocator, candidato de dispositivo ou autorização implícita para ensaio.

## Validação e próximo passo

Testes offline: todos os 1.024 offsets relativos numa unidade sintética,
2.000 geometrias adicionais, negativos de perfil/export/namespace/proveniência
e recusa de claims de posse mesmo com todos os exports presentes. Não são
testes de concorrência do kernel ou de aquisição no Quest.
Suíte completa: **104 grupos host aprovados, zero falhas/ignorados**; um grupo
novo de revisão, não um ensaio de allocator no aparelho.

Próximo gate: encontrar um **protocolo suportado de lifetime/admissão** para
A01/A02, antes de procurar candidatos ou escrever um runner. A falta desses
exports bloqueia a adaptação direta simples, não prova impossibilidade geral
de boot. Não repetir buddy/CMA, reduzir proteções, tomar pools privados ou
flashear um kernel para adicionar exports por conta própria.

Evidência: `private-diagnostics/contig-range-review-01/`. Hashes e inventário
de interfaces no resultado offline; dados privados anteriores preservados.
Sem commit/push.
