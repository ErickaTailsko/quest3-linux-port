# Allocator experimental: sete concessões buddy adjacentes

## O que foi implementado

Núcleo C real em `quest3/buddy-imagefit/buddy_fit.c`, não apenas um modelo
aritmético. Não possui module_init, sysfs, parâmetros, runner ou caminho de
deployment. **Não foi obtido destino no Quest.**

Uma única chamada buddy não pode conceder 28 MiB neste stock. Isso não impede
que sete concessões de 4 MiB sejam adjacentes. O núcleo pede exatamente ordem
10 por chamada e aceita o conjunto apenas após verificar os sete retornos.

Essa alternativa não precisa de lookup de símbolo não exportado, escolha de
PFN, acesso ao bitmap CMA ou wrapper novo de alloc_contig_range. Não foi adotada
automaticamente como substituição da política CMA; é candidato isolado.

### Contrato de aquisição

- Perfil fixo: página 4 KiB, MAX_ORDER=11, sete blocos de ordem 10.
- Zero a sete chamadas, primeira falha interrompe a transação; sem retry,
  mudança de tamanho, compaction explícita ou loop de novas tentativas.
- GFP_KERNEL | __GFP_NORETRY | __GFP_NOWARN, sem pedir MOVABLE/HIGHMEM/NOFAIL/ZERO.
- Self-reference antes da primeira chamada; handles e metadados em record que
  deve residir em storage core, com acesso serializado pelo futuro caller.
- page_to_phys somente nas páginas retornadas pelo allocator.
- Sort de uma cópia dos endereços, sem trocar os handles originais de lugar.
- Sete faixas inteiras de 4 MiB, distintas, alinhadas, sem overflow e adjacentes.
  Base resultante alinhada a 4 MiB satisfaz o requisito Image de 2 MiB.
- Em sucesso, conservam-se os **sete** handles; não há escrita de payload.

Não há garantia de contiguidade dos retornos. Uma transação pode adquirir sete
blocos e rejeitar todos por lacuna. Mesmo com RAM livre suficiente, ordem 10
pode falhar. A soma de 28 MiB é o limite das concessões diretas retidas, não
limite de todo impacto transitório do kernel com reclaim/compaction/vendor hooks.
NORETRY não é prazo duro nem garantia de retorno imediato.

### Contrato de liberação

Em recusa conhecida, desfazer apenas concessões próprias. Em sucesso, a função
de release separada usa cada struct page original e **ordem 10**, uma vez.
Nunca __free_pages(base, 13), free_contig_range ou cma_release nesse conjunto.

O par buddy __free_pages tem retorno void: não há booleano de sucesso a inventar.
A validação de toda a lista ocorre antes da primeira liberação. Lista duplicada,
alias físico duplicado ou dano detectado preserva a self-reference e congela
o record, sem tentativa de “consertar” ou liberar handles duvidosos.

As funções pressupõem caller serializado e storage persistente; o núcleo não
implementa por si um mutex, sysfs, lifetime de módulo carregável ou controlador
de conclusão remota. Não habilitar isso no alvo apenas porque o C compilou.
O caller deve manter lifetime de execução independente ao redor da chamada,
inclusive após module_put; uso pretendido é somente dentro do init de um
futuro ensaio one-shot, não um callback sysfs ou API exportada sem essa retenção.

## Validação executada

1. Corpos C reais compilados com doubles host e UBSan.
2. Todas as **5.040 permutações** dos sete blocos contíguos aceitas e liberadas
   pelos handles originais, sem ordenar/reescrever a lista de concessões.
3. Falha em cada uma das sete chamadas; pin recusado; gaps; desalinhamento;
   overflow de fim exclusivo; retorno duplicado; lista de release danificada;
   chamadas repetidas e perfis PAGE_SHIFT/MAX_ORDER incompatíveis.
4. Allowlist explícita de chamadas e negativos contra CMA/ACR, lookup privado,
   phys_to_virt, payload memcpy/memset, ZERO/NOFAIL, callbacks e workqueue.
5. Compilação **somente do core** para ARM64 nos diretórios novos
   `.work/buddy-imagefit-stock-out-01/` e `.work/buddy-imagefit-core-src-01/`.
   Os 2.336 arquivos da preparação original foram reconferidos intactos.
6. Config protegida preservada; comandos contêm Full LTO, CFI estrito/cross-DSO,
   SCS/x18, stack protector e PAC/BTI. LLVM IR AArch64 contém os corpos e
   referências de aquisição/liberação. Não foi linkado um .ko.

Suíte completa: **98 grupos host aprovados**, zero falhas/ignorados; um grupo
novo. Nenhum desses grupos constitui uma concessão de RAM no Quest.

## Próximo gate concreto

Implementar wrapper de ensaio próprio, com identificação/máquina/âncoras exatas,
uma transação fixa, report sem PA, release imediato no ensaio e preservação de
estado incerto. Testar error/report/controller, linkar e inspecionar ELF final,
imports/CRCs e storage core antes de propor execução no Quest.

O ensaio futuro não reterá staging ou saltará para o Image. Só um sucesso real
permitiria discutir retenção e integração dos sete handles com o loader.
Também não prova DMA-safe, cache publicado, entrada ARM64, USB ou logs retidos.

Evidência: `private-diagnostics/buddy-imagefit-core-01/`.
Zero comandos Quest, concessões no alvo, liberação de terceiros, driver shutdown,
mudança de anchors/proteções/Image, commit ou push neste incremento.
