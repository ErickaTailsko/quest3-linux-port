# DMA sync não substitui genericamente o leaf de publicação

Revisão de fonte stock local, sem executar APIs, criar mappings, adquirir RAM
ou operar no Quest. Continuação do
[contrato DMA oficial](2026-11-25-cache-dma-contract-official-review.md).

**Decisão:** rejeitar a substituição genérica do helper por
`dma_sync_single_for_device(dev, endereço, size, dir)` sem um contrato DMA
real e completo. Não é rejeição da API para seus usos legítimos. B0 permanece
PENDING para o leaf e sua geometria/contexto.

## 1. Export disponível não define efeito universal

Module.symvers fornecido:

| Símbolo | CRC | Provider / tipo |
|---|---|---|
| dma_sync_single_for_device | 0xb4e629b0 | vmlinux / EXPORT_SYMBOL |
| dma_sync_single_for_cpu | 0xcabe9831 | vmlinux / EXPORT_SYMBOL |
| dma_map_page_attrs | 0xfcac9d05 | vmlinux / EXPORT_SYMBOL |

Esses registros não aprovam import para candidato mínimo nem fornecem
device/handle/mapping válido. A função sync recebe **dma_addr_t**, não VA
kernel nem PA universal. `dma_map_direct()` consulta `dev->dma_mask`
(`kernel/dma/mapping.c:134–138`): não passar NULL ou dispositivo inventado.

O dispatcher (`mapping.c:268–280`) escolhe caminho direto ou callback das ops.
Callback ausente não implica chamada de manutenção. `debug_dma_sync_*` não
é barreira nem recibo de publicação física.

## 2. Ramos e efeitos distintos

| Caminho fonte | Comportamento observado | Consequência para a substituição |
|---|---|---|
| `kernel/dma/direct.h:54–64` | dma_to_phys; possível sync SWIOTLB; arch_sync só se dispositivo não coerente | Retorno não prova execução de DC; endereço pode corresponder ao bounce buffer |
| `drivers/iommu/dma-iommu.c:763–773` | Retorna se coerente; caso contrário traduz IOVA e chama arch_sync | Requer domínio/mapping válido; dma_addr_t não é PA |
| `drivers/iommu/dma-mapping-fast.c:298–311` | Consulta coerência da IOVA, traduz e chama wrapper Qualcomm | Resultado depende do mapping/ops vendor reais |
| `kernel/dma/swiotlb.c:720–750` | Pode copiar entre buffer original e bounce conforme direção/alvo | Não é operação apenas de cache, e a cópia pode alcançar outro recurso |

A config preparada habilita IOMMU_DMA e SWIOTLB. Isso torna os caminhos
relevantes para revisão, mas não identifica qual deles um dispositivo concreto
usa no runtime. Não escolher rota por nome de símbolo ou presença na config.

`dma_need_sync()` (`mapping.c:628–636`) consulta rota/ops; true não é prova de
qual sequência ocorrerá e false não significa que RAM arbitrária esteja
publicada para entrada de outro kernel. Não usá-la como autorização de handoff.

## 3. Wrapper Qualcomm: dependência concreta, não primitiva independente

`drivers/iommu/qcom-dma-iommu-generic.c:43–63` declara explicitamente que volta
à camada DMA: converte PA com `phys_to_dma(qcom_dma_iommu_dev, ...)` e chama
`dma_sync_single_*` nesse dispositivo interno.

O probe (665–696) atribui o ponteiro, recusa dispositivo coerente, inicializa
reserved-memory/CMA, pool atômico e mask de 64 bits antes de marcar pronto.
Não copiar o dispositivo nem presumir que um ponteiro global implica probe
completo. O código não vira getter público de cache/lifetime.

O remove (713–716) não constitui contrato de pin para callers externos.
Não resolver o global privado, transplantar wrapper ou tomar associação a
CMA como autorização para alocar/emprestar esse pool.

## 4. Attributes, direção e limites da garantia documental

`Documentation/core-api/dma-attributes.rst:46–68` documenta
`DMA_ATTR_SKIP_CPU_SYNC` para famílias map/unmap quando o domínio já foi
transferido. Esse atributo **não é argumento da função sync_single**; não
misturar interfaces para deduzir efeito de uma chamada particular.

`arch/arm64/mm/dma-mapping.c:17–27` e `cache.S:225–246` ligam direção a
manutenção diferente. TO_DEVICE e FROM_DEVICE não são sinônimos de
clean/invalidate genérico. Um contrato de coerência CPU↔dispositivo também
não equivale automaticamente às condições de MMU/cache exigidas pelo novo
kernel após shutdown.

As garantias documentadas de alinhamento e bordas por página continuam úteis
no seu domínio; esta revisão não as revoga. Não autorizam criar mapping
artificial, escolher device fictício ou exigir que todos os ramos executem DC.

## 5. Disposição e próximo gate

- Substituição universal por DMA sync: **REJECT por incompatibilidade de
  contrato**, sem afirmar falha de uma execução histórica.
- Uso legítimo DMA: depende de device, mapping, direção, recursos e lifetime
  reais; não implementado/admitido por esta revisão.
- Leaf/ABI/geometria: **PENDING**. Sem novo import, callback ou bypass CFI.
- Próximo gate host: estudar envelope por páginas como hipótese de bordas
  separada do passo S, com testes de containment e recusa fora do perfil;
  não transformar a garantia DMA em G de hardware verificado.

Nenhuma prova de ownership, PoC físico ou boot foi adquirida. Sem candidato,
build, operação no Quest ou novo push; progresso global ~40% subjetivo.
Evidência: `private-diagnostics/dma-sync-not-generic-flush-review-01/`.
