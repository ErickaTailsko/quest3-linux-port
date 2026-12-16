# Contrato DMA oficial — garantias úteis e limites para o leaf

Pesquisa documental autorizada pelo usuário: leitura de documentação oficial
Arm/Linux na web, sem executáveis, build, dispositivo ou push.
Continua a [revisão cacheinfo](2026-11-25-cacheinfo-geometry-evidence-review.md).
**B0 permanece PENDING.** Não houve adoção de ABI v2 nem valor real de G aprovado.

## 1. Garantia documentada que precisa ser considerada

A documentação oficial Linux **5.10.0**, alinhada à família da árvore local,
foi lida em:

- https://www.kernel.org/doc/html/v5.10/core-api/dma-api.html
- Fonte RST: https://www.kernel.org/doc/html/v5.10/_sources/core-api/dma-api.rst.txt

Na seção Streaming DMA mappings, o documento exige bordas em linhas de cache
e recomenda fronteiras de página quando o tamanho não é conhecido, afirmando
que estas também são fronteiras de linha. Exige sincronização TO_DEVICE após
a última modificação e antes da entrega.

Na seção `dma_get_cache_alignment()`, há garantia explícita de alinhamento e
largura para mapping/partial flush, permitindo valor maior que a linha real,
com uma ou mais linhas cabendo exatamente nessa largura.

A mesma redação relevante existe localmente em
`Documentation/core-api/dma-api.rst:273–288,607–621`. A página atual
`https://docs.kernel.org/core-api/dma-api.html` também foi consultada, mas
não foi usada para inferir disponibilidade de APIs modernas no kernel 5.10.

Portanto, não é correto tratar toda informação pública de alinhamento como
mero palpite: existe **contrato de software documentado no domínio DMA**.
Isso é distinto de afirmar que um máximo arbitrário de cacheinfo prova G.

## 2. O que a implementação local realmente retorna

`include/linux/dma-mapping.h:537–543` implementa a função inline:
quando existe `ARCH_DMA_MINALIGN`, retorna essa constante; caso contrário, 1.
Em `arch/arm64/include/asm/cache.h:51`, a constante é 128.

Não é leitura de CTR, detecção de linhas por CPU ou aquisição de lifetime.
Por ser inline, não se deve procurar ou fabricar um import externo dessa
função para torná-la disponível.

`Documentation/core-api/dma-api-howto.rst:898–910` atribui à arquitetura a
responsabilidade de escolher alinhamento que evite cacheline sharing em buffers
kmalloc usados para DMA. `arch/arm64/mm/dma-mapping.c:41–50` faz WARN/TAINT
para dispositivo não coerente quando CWG local excede o alinhamento.

Um warning é diagnóstico, não recusa universal de uso ou prova de que uma
condição ruim nunca existiu. Ausência de warning numa captura parcial também
não comprova a adequação do alinhamento. Não foi feito novo acesso a logs.

## 3. Duas hipóteses condicionais, nenhuma selecionada

| Hipótese documental | O que pode sustentar | Obrigações ainda abertas |
|---|---|---|
| Bordas de extensão integral em páginas | Evitar compartilhamento nas bordas sob o contrato DMA documentado | Propriedade de todas as páginas, mapping/contexto e aplicabilidade à operação real |
| Alinhamento retornado por dma_get_cache_alignment | Contrato de alinhamento/largura para mapping/partial flush | Premissas da arquitetura e vínculo entre esse domínio e o leaf manual |

Não converter automaticamente a constante 128 em G verificado, nem usar
PAGE_SIZE como passo S. Bordas seguras não garantem cobertura de todas as
linhas: continuam obrigações independentes.

O modelo `cache_effect_envelope.py` aceita somente o perfil sintético existente
de tamanhos 16–256. Esta revisão não o amplia para página nem reinterpreta
seus PASS. Uma futura hipótese de envelope por página deve ter contrato,
testes e versão próprios, sem alegar medição de cache.

Não escolher um dispositivo fictício, criar DMA mapping ou invocar DMA sync
para obter um substituto do helper. A API é orientada a dispositivo/direção/
handles e pode envolver IOMMU/bounce buffers; não é uma operação genérica sem
efeitos para handoff. Endereço DMA não é automaticamente PA do novo kernel.

## 4. Clean, invalidate e barreiras: o que a fonte indica

`arch/arm64/mm/cache.S:130–167` trata linhas parciais de invalidação com
clean+invalidate nas bordas para evitar perda de dados; isso mostra que
trocar clean por invalidate não é transformação semântica neutra.

O caminho clean PoC (171–192) usa o macro `cvac, sy`, que contém alternatives
para workaround; flush usa `civac, sy`. O encadeamento em
`arch/arm64/mm/dma-mapping.c:17–32` faz parte de contratos de sincronização
DMA distintos. Esses corpos privados continuam não exportados para o
candidato, e não foram copiados.

Uma DSB não cria ownership, não exclui escrituras posteriores e não demonstra
por si só I-cache ou isolamento DMA. A fonte local é evidência da implementação
pretendida, não verificação normativa completa dos efeitos físicos.

## 5. Limitação da consulta Arm — registrada, não contornada

As URLs oficiais tentadas foram:

- https://developer.arm.com/documentation/ddi0601/latest/AArch64-Registers/CTR-EL0--Cache-Type-Register
- https://developer.arm.com/documentation/den0024/a/Caches/Cache-maintenance

O fetch não forneceu texto verificável; a coleta documental subsequente
registrou **HTTP 403** em ambas. As respostas de erro foram arquivadas como
erro, não como cópia do manual. Não houve tentativa de burlar controle de
acesso, usar credenciais/cookies ou promover espelho não oficial a fonte primária.

Consequentemente, **não há nesta etapa citação Arm verificada** que feche CWG,
o envelope de CVAC/CIVAC, efeitos em níveis de cache ou barreiras requeridas
para o contexto proposto. Não concluir que a documentação não existe.

## Disposição

Avanço: identificada garantia oficial de alinhamento DMA, com implementação
local constante e escopo explícitos. A hipótese de bordas por página merece
revisão sem exigir medição exata de cada linha, mas ainda não fecha L11–L14.

Próximo gate: ligar o contrato de alinhamento à operação/contexto realmente
propostos, ou obter referência Arm acessível e verificável. Não requer
operação no Quest; não justifica começar candidato/build.

Evidências: `private-diagnostics/cache-official-documentation-review-01/`,
incluindo fonte RST oficial, URLs/status/hashes e snapshots locais. Sem teste
novo de hardware ou grupo novo; progresso ~40% subjetivo.
