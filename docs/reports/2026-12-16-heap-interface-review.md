# DMA heaps: verificação do acesso e das interfaces stock

A enumeração local do ADB mostrou apenas o Quest selecionado em estado
`device`. O intento somente leitura `heap-interface-read-01` parou com
status de transporte 127, stdout vazio e diagnóstico de `su` inacessível
ou não encontrado. Sem frame de conclusão, a execução remota permanece
inconclusiva. Não foi possível validar boot, config, DT nem nomes de heaps
atuais. Não inferir perda permanente de root ou mudança de firmware.
Guard consumido; nenhuma chamada posterior ao aparelho. Nenhum pedido de
alocação, abertura de heap ou carga de módulo fez parte do comando.

## O que os arquivos anteriores demonstram

A análise abaixo usa a captura DT 04, não o boot atual. Dos nove filhos
de `qcom,dma-heaps`, oito são CMA e um é carveout seguro. Os nove vínculos
`memory-region` apontam para regiões distintas, nenhuma marcada como CMA
padrão. A classificação usa `include/linux/qcom_dma_heap_dt_constants.h`
e `drivers/dma-buf/heaps/qcom_dt_parser.c`. Não prova registro em runtime.

Na árvore `drivers/dma-buf/heaps/`:

- `qcom_system_heap.c:294–323` junta páginas numa tabela scatter-gather.
  `qcom_dynamic_page_pool.h:37–41` usa ordens 9, 4 e 0 em 64 bits. Com páginas
  de 4 KiB, o maior bloco é 2 MiB; 28 MiB exigiriam pelo menos 14 blocos,
  sem garantia de adjacência. Um único DMA-BUF não resolve a contiguidade.
- `qcom_cma_heap.c:84,171` chama CMA na área do dispositivo. Os pools
  dedicados e o carveout seguro estão fora do escopo.
- `qcom_bitstream_contig_heap.c:32–43,66–75` depende do heap de display
  e empresta o buffer a um domínio protegido. Não é uma fonte independente
  de RAM geral; a opção de build não demonstra ativação.

Nenhuma dessas interfaces fornece aqui um contrato aprovado para a Image.
Uma lista nova de nomes não mudaria, por si só, esse resultado. Se houver
retomada, verificar primeiro o contexto de acesso em um procedimento novo,
sem repetir este guard. Não há destino retido nem boot alternativo.

Evidência privada: `private-diagnostics/heap-interface-read-01/`.

## Reconexão informada pelo usuário — leitura 02

Procedimento novo, com journal e guard próprios. Seis etapas concluídas:
enumeração única, UID 0, checkpoint inicial, release, hash de config e hash
do DT. Release e config coincidiram. O boot difere da captura 04; o hash
bruto do DT não corresponde à âncora nem a nenhum dos 31 arquivos DTB
locais abaixo de 1 MiB comparados em `quest3/` e `private-diagnostics/`.
Parada local após a resposta válida do hash, sem comando posterior. Não
houve inventário de heaps, checkpoint final, carga ou tentativa de alocação.
Não inferir que a diferença é apenas RPC sem captura integral e comparação.
O procedimento 01 permanece inconclusivo. Evidência: `private-diagnostics/heap-interface-read-02/`.
