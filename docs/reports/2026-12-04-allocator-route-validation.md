# Validação das rotas de allocator stock — nenhum destino Image adquirido

## Resultado

**Não foi obtida uma nova concessão dos 28 MiB.** Foi validado offline que
trocar o nome da API por buddy, alloc_pages_exact ou DMA não fornece, por si,
uma nova rota apta para esse pedido no perfil stock.

O allocator CMA real já existe e foi exercitado: o par curto de 2 MiB funcionou;
o pedido Image de 28 MiB não foi concedido no último ensaio instrumentado.
Não chamar esse histórico de “allocator de Image validado”.

O pedido atual do usuário orientou revisão de alternativas, sem repetir
automaticamente alocação, ampliar tamanho, liberar buffers ou contornar anchors.
Nenhum novo comando no Quest foi emitido nesta revisão.

## Fonte, config e tabela stock

Image trim4 tem image_size de 28.049.408 bytes; arredondamento conservador
para alinhamento de 2 MiB pede **29.360.128 bytes = 28 MiB = 7.168 páginas**.

| Rota | Validação | Decisão neste estágio |
|---|---|---|
| alloc_pages / buddy | 4 KiB por página; MAX_ORDER=11; ordem máxima aceita 10, 4 MiB | 28 MiB requer ordem 13, rejeitar antes de chamar |
| alloc_pages_exact | Calcula get_order(size) e chama __get_free_pages antes de aparar a cauda | Mesma limitação; “exact” não evita ordem 13 |
| alloc_contig_pages | Função que busca ranges em zonas, presente na fonte | Não consta da tabela de exports stock; não importável normalmente pelo módulo |
| alloc_contig_range + free_contig_range | Par exportado, concessão real em retorno zero | Precisa política nova e revisada de seleção de range, não implementada aqui |
| cma_alloc + cma_release | Par exportado, coordena bitmap e ACR | Último pedido Image recusado; nenhuma nova tentativa nesta revisão |
| DMA-direct | Tenta CMA; em falha usa buddy com get_order(size) | Não cria capacidade independente de CMA/buddy |
| DMA com IOMMU / vmalloc | Continuidade DMA/virtual não comprova continuidade física | Não usar IOVA/VA como destino PA de Image |

Verificação diretamente na tabela stock:
`quest3/artifacts/reference-kernel/Module.symvers`. O relatório guarda CRC,
provider, tipo e namespace dos exports relevantes; isso não prova equivalência
completa de fonte/binário nem autorização para invocar todos eles.

Referências principais:

- `include/linux/mmzone.h:26–32`: MAX_ORDER e maior bloco.
- `mm/page_alloc.c:5207`: rejeição de ordem >= MAX_ORDER.
- `mm/page_alloc.c:5452–5478`: contrato/corpo de alloc_pages_exact.
- `mm/page_alloc.c:8838–8999`: ACR vendor de cinco argumentos.
- `mm/page_alloc.c:9045–9102`: busca alloc_contig_pages, sem export.
- `kernel/dma/direct.c:79–116`: CMA e fallback buddy.
- `kernel/dma/mapping.c:477–515`: despacho DMA e par de liberação.

## Por que não resolver alloc_contig_pages por endereço

Não é aceitável procurar símbolo não exportado via kallsyms/kprobe, adivinhar
offset, converter um endereço em função ou desabilitar CFI/MODVERSIONS.
O fato de o corpo existir na fonte não cria um contrato importável pelo módulo.
Também não copiar estruturas privadas do CMA para “abrir” outra janela.

## Possibilidade nova que exige projeto, não uma chamada improvisada

O ACR exportado **é** um allocator de range: somente retorno zero concede
as páginas ao chamador, liberáveis pelo par free_contig_range. Receber um PFN
como argumento não torna essa API inválida; o problema é demonstrar que a
política do wrapper escolhe candidatos válidos e preserva o estado do sistema.

Um wrapper futuro fora do CMA precisaria revisar, no mínimo:

- Enumeração de RAM online, holes, zone única, overflow e envelope de isolamento.
- Exclusão de CMA/pools dedicados/reservas e tipo homogêneo MIGRATE_MOVABLE
  em **todo** o envelope, incluindo alinhamento externo da implementação.
- Sincronização com hotplug, alterações de tipo, isolamento e concorrência.
- Inicialização completa do acr_info vendor e tratamento de todos os retornos.
- Busca e impacto limitados, sem loop de tentativas ou promessa de prazo duro.
- Contabilização original da concessão, liberação só de páginas próprias,
  retenção em estado incerto e nenhum staging antes da validação do retorno.

Na fonte, has_unmovable_pages rejeita CMA para um pedido MIGRATE_MOVABLE
(`page_alloc.c:8618–8627`). Isso não substitui a revisão completa do wrapper:
o isolamento/undo atua sobre o envelope, e leitura de metadata não concede posse.
Não usar o CMA bitmap por fora, não selecionar um PFN de “memória livre” para
escrita, nem migrar/liberar reservas de drivers por conta própria.

Essa rota permanece **PENDING**, não implementada ou aprovada para hardware.
A ausência de uma função exportada pronta não prova impossibilidade geral;
é evidência contra apresentar uma alternativa plug-and-play como validada.

Atualização posterior: outra alternativa experimental evita selecionar PFNs
para ACR: adquirir sete blocos buddy de 4 MiB e aceitar apenas se a união dos
retornos for contígua. O limite acima é **por chamada**, não uma prova contra
uma união de concessões adjacentes. Núcleo C implementado/testado offline em
`quest3/buddy-imagefit/`; ainda sem ensaio no Quest, runner ou substituição da
política CMA vigente. Ver
[núcleo buddy adjacente](2026-12-04-buddy-imagefit-core.md).

## Verificações produzidas

`quest3/allocator-route-review/review.py` calcula a geometria e cruza o perfil
capturado com exports. Não tem ADB, operação de módulo ou caminho de alocação.
Testes cobrem ordem/limite, borda 4 MiB, exports ausentes/duplicados, config
inesperado, diferença entre API disponível e concessão e proibição de claims
de posse/boot.

**97 grupos host aprovados**, zero falhas/ignorados, um grupo novo de revisão
de rotas. Não são 97 testes de alocação no Quest nem validação de um novo allocator.
O código CMA diagnóstico, o Image, as proteções e os anchors permanecem iguais.

Evidência: `private-diagnostics/allocator-route-review-01/`.
Sem alocação, retenção de RAM, liberação de terceiros, driver shutdown, salto,
commit ou push. BusyBox no novo kernel continua não demonstrado.
