# Trim5 — atributos previstos do mapeamento linear

Verificação offline separada da suíte portátil:
`python3 quest3/layout-review/check-trim5-map-contract.py`. Requer o ambiente
local do ensaio de retenção. Compila dois objetos LLVM temporários, sem módulo.
As 14 opções selecionadas coincidem com a configuração stock; os arquivos de
configuração completos diferem (inclusive opções de ferramentas e fornecedor).

## Resultado

- Em `arch/arm64/mm/mmu.c:496–538`, o caminho inicial para bancos comuns usa
  `pgprot_tagged(PAGE_KERNEL)`. Com KFENCE configurado, pede `NO_BLOCK_MAPPINGS`
  e `NO_CONT_MAPPINGS`. Isso não descreve todas as regiões nem mudanças posteriores.
- `asm/pgtable.h:495` troca o índice de atributos. O contrato compilado confirmou
  a mudança de 0 para 1, preservando os demais bits, inclusive compartilhamento,
  escrita, PXN e UXN. O teste não fixa o bit NG dependente de política.
- `arch/arm64/mm/proc.S:60–72` inicializa ambos os índices como Normal (0xff).
  `arch/arm64/kernel/mte.c:249–265` pode mudar o índice 1 para Normal Tagged
  (0xf0). `CONFIG_ARM64_MTE=y` não prova que essa mudança ocorreu. Um índice
  isolado não determina o tipo efetivo em uma CPU e instante específicos.
- O corpo positivo no IR otimizado contém apenas retorno após ignorar metadados
  de debug. No controle negativo, exigir índice 0 do mapeamento marcado deixa
  uma chamada `__compiletime_assert_*`. A geração de bitcode sozinha teve
  sucesso nos dois casos; o verificador exige a distinção no IR.

## Limites da observação

Na tabela stock revisada, `walk_page_range` é exportada, mas trata intervalos
sem VMA como lacunas (`mm/pagewalk.c:400–436`). `walk_page_range_novma`,
descrita para tabelas sem VMA, e `init_mm` não constam nos exports. Assim,
essa interface pública não valida os descritores do mapeamento linear.
`stream_review()` verifica as páginas concedidas e a correspondência de
endereços; não lê descritores nem MAIR. Não existe concessão retida.

Próxima decisão: identificar uma fonte suportada de evidência de atributos
efetivos e estabilidade na janela de interesse. Sem essa evidência, continuam
pendentes a exclusão de aliases incompatíveis, o domínio das CPUs e a publicação
até PoC. Nenhum valor de CWG foi inferido.
