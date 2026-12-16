# Mapping e aliases — obrigações separadas dos rótulos PA

Revisão documental de fontes locais, sem criar mappings, consultar PTEs no
Quest, adquirir RAM ou implementar caller/helper. Continua o
[binding host de páginas](2026-11-25-staging-page-binding-host.md).
**B0 PENDING; nenhum mapping real foi aprovado.**

## 1. Fundamento fonte e limites

`arch/arm64/include/asm/memory.h:254–298` distingue linear map de imagem
kernel; `phys_to_virt()` aplica aritmética com PHYS_OFFSET/PAGE_OFFSET.
Não instala PTE, consulta validade de toda a faixa ou retém um recurso.
`virt_to_phys()` não é tradutor universal de VA vmalloc nem de dma_addr_t.
O comentário em 283–286 remete endereços DMA ao suporte DMA próprio.

`virt_addr_valid()` (375–378) combina classe de linear map com `pfn_valid()`.
Em `arch/arm64/mm/init.c:263–291`, esse último verifica PFN/seção/memblock
conforme o caso; não adquire memória nem exclui uso por terceiros. Um teste no
primeiro PFN não demonstra continuidade/atributos/lifetime do intervalo inteiro.

`kernel/iomem.c:30–40,71–127` mostra que `memremap(WB)` pode devolver o
direct map existente, e recusa certos pedidos mixed/aliases de System RAM.
Mapping bem-sucedido não é alocação nem pin do proprietário.
`memunmap()` não devolve páginas CMA/buddy ao allocator.

`arch/arm64/mm/ioremap.c:44–48` recusa RAM pelo caminho genérico;
`ioremap_cache()` (85–94) pode reutilizar a conversão de RAM. Não usar
ioremap/uncached como atalho para contornar publicação de linhas dirty.
Os ramos/checks fonte não são prova de que toda uma faixa arbitrária é segura.

`mm/vmalloc.c:2389` descreve vmap como mapping de array de páginas para espaço
**virtualmente** contíguo. Uma base VA e um tamanho não demonstram PA contígua.
Não aplicar virt_to_phys à base e extrapolar sobre páginas vmapped.

## 2. Atributos e configuração não são PTEs observadas

`asm/pgtable-prot.h:36–72` distingue Device, Normal NC/WT/Normal e permissões
RO/RW/execução; PROT_DEFAULT inclui shareability. PAGE_KERNEL é uma definição
fonte, não evidência de que todo VA atual possua esse mapping.

Config preparada: VA_BITS=39, PA_BITS=48, RANDOMIZE_BASE, SPARSEMEM_VMEMMAP
e proteções STRICT_KERNEL_RWX/STRICT_MODULE_RWX habilitadas; DEBUG_VIRTUAL
e KASAN desabilitados. Esses são fatos dos bytes de config fornecidos, não
medições do runtime. Não transplantar bases ou derivar canonicalidade de um
endereço sintético de PA. Não reutilizar macros de function_nocfi como bypass.

## 3. Matriz obrigatória por recurso e fase

| ID | Obrigação | O que não basta |
|---|---|---|
| M01 — identidade/posse | Recurso real autorizado, objeto/handle original, extensão inteira e liberação correspondente retidos | ID, PA, fingerprint, iomem ou pfn_valid |
| M02 — domínio de endereço | Distinguir VA de escrita, VA de manutenção, PA destino e eventual DMA/IOVA; unidades/larguras e tags revisadas | Cast, phys_to_virt ou um campo único chamado address |
| M03 — relação completa | Para toda a faixa e seus envelopes, demonstrar traduções/offsets e continuidade exigida; segmentar se necessário | Traduzir só a base ou assumir contiguidade de vmap |
| M04 — atributos | Tipo Normal/cache policy/shareability e permissões efetivas compatíveis nos aliases relevantes | Nome PAGE_KERNEL, flag WB solicitada ou config isolada |
| M05 — aliases | Inventário e estabilidade dos aliases relevantes, inclusive escrita e DMA; compatibilidade de atributos | Um registro de mapping ou ausência de alias num snapshot |
| M06 — permissões/código | Escrita/execução e publicação de código em fases revisadas, sem enfraquecer W^X, CFI/SCS/PAC/BTI | Tornar RWX ou remapear uncached para evitar revisão |
| M07 — lifetime separado | Alocação, mapping, páginas, provedor e código vivos durante todo uso; teardown ordenado | Mapping não nulo, referência a descriptor ou pointer global |
| M08 — última escrita | Última escrita por qualquer alias antes da manutenção final; writers/DMA excluídos até uso | Readback pelo mesmo mapping, checksum ou clean anterior |
| M09 — contexto | MMU/tabelas/CPU/IRQs e validade do VA na fase de chamada demonstrados | Validação pré-shutdown reaproveitada após mudança de contexto |
| M10 — mudança/invalidação | Mudanças de PTE, atributos, TLB, aliases, recurso ou domínio de CPU invalidam evidência anterior | Reusar relatório/hash como prova de continuidade |

Cada obrigação requer evidência e mecanismo de lifetime próprios. Não há campo
booleano de caller que possa provar essas propriedades para um adaptador.
Fonte/ABI/metadados são evidência parcial, não autorização de leitura de PTEs
ou de nova operação no dispositivo.

## 4. Relação com os seis recursos do binding

- Image/initrd/DT: separar extensão retida, prefixo/padding e bytes escritos;
  o envelope de manutenção deve permanecer próprio também nas bordas.
- Código: VA de bytes escritos e endereço de execução precisam de relação
  explícita e publicação I-cache própria; ser módulo executável não resolve isso.
- PGD/PUD: posse e publicação das páginas não demonstram que as entradas
  implementem os mappings esperados ou permaneçam válidas na transição.

O buffer de streaming também exigiria mapping/lifetime/exclusão no writer
real; não integra automaticamente o conjunto de seis recursos publicados.
Seu tamanho de 64 KiB não define PAGE_SIZE, cache line ou G.

O modelo existente usa rótulos PA e não prova M02–M10. Mesmo uma relação
aritmética VA_base+offset ↔ PA_base+offset não prova presença de PTEs, atributos,
aliases ou propriedade. Preservar isso como hipótese, não como mapping verificado.

## 5. Imports não autorizam criar mappings

Symvers fornecido contém `memremap` (0x4d924f20), `memunmap` (0x9e9fdd9d),
`vmap` (0x0f3b10bd), `vunmap` (0x94961283), `pfn_valid` (0x51e77c97),
`__ioremap` (0x6b4b2933), `ioremap_cache` (0xe7698027), todos vmlinux,
EXPORT_SYMBOL, sem namespace declarado. É apenas inventário read-only.
Nenhum foi acrescentado à política do candidato ou invocado.

## Disposição e próximo gate

M01–M10 especificados, sem aprovação operacional. Próximo passo host possível:
modelo estritamente aritmético de projeção VA/PA com envelopes e segmentos,
recusando buracos/aliases incompatíveis declarados, mas mantendo mapping real,
inventário exaustivo de aliases e lifetime PENDING mesmo com dados coerentes.

Não resolver M01–M10 criando um wrapper ou um mapping para obter resultado
positivo. B0, geometria/erratas e caller retention continuam pendentes.
Sem candidato/build/Quest ou novo push; progresso ~40% subjetivo.
Evidência: `private-diagnostics/mapping-alias-obligations-review-01/`.
