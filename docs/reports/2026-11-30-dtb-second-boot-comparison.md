# DT do novo boot capturado — divergência novamente em capabilities RPC

**Captura read-only autorizada concluída.** Foram lidos **698.964 bytes**,
abaixo do limite de 1 MiB. Boot nos checkpoints antes/depois corresponde ao
preflight 04. Os três comandos root foram somente boot-before, captura limitada
do FDT com guard de boot e boot-after com guard de boot.

Hash bruto capturado, igual ao observado no preflight 04:
`6585b88443fb974d60956d5db9801bd47b203e2bb77f1ed23afb4dc563d5515a`.
Nenhum outro comando no aparelho depois disso. Sem escrita solicitada, módulo,
registro de callback, aquisição de RAM ou operação de boot.

## Comparação com a captura anterior revisada

Base: `private-diagnostics/dtb-anchor-capture-01/live.dtb`, SHA
`94146e12b63c956f21c66601eac354044702d0d520e25d93f693e6088ea64741`.

| Item | Resultado |
|---|---|
| Tamanho de ambos | 698.964 bytes |
| Nós de ambos | 4.366 |
| Header, memreserve e boot CPU | Idênticos |
| Memória / reserved-memory / CMA padrão | Todas as propriedades idênticas |
| Outros 4.365 nós/propriedades | Idênticos |
| Nó renomeado | `/hypervisor/qcom,resource-manager-rpc@<capability-id>` |
| Propriedade alterada nesse nó | Somente `reg`, 16 bytes |
| Outras propriedades do nó renomeado | Idênticas, incluindo full-duplex |
| Diferenças brutas | **31 bytes**, confinados ao sufixo unit-address e reg |

O pareamento do nó não foi presumido pelo prefixo: conjuntos de propriedades
iguais e apenas reg diferente; nenhum outro nó comum mudou de propriedade.
Nas duas capturas, o unit-address corresponde ao primeiro u64 de reg.

Checagem adicional local: mascarar somente os dois spans exatos de 16 bytes
em clones dos blobs produz igualdade do blob inteiro. Não foi reescrito DT
para o aparelho, e essa máscara **não é uma política de aceitação runtime**.

O dtc local de `.work/usb-trim3-build-out/scripts/dtc/dtc` aceitou os dois
blobs; nesta comparação emitiu **189 warnings em cada um**, com categorias/
contagens iguais. Warnings/DTS permanecem privados; não se afirma DT sem
warnings nem equivalência runtime a partir deles. O binário e sua identidade
ficam registrados na evidência da comparação.

## Interpretação e limites

A fonte local `drivers/virt/gunyah/gh_msgq.c:640–687` lê os u64 de reg como
capid, índices TX/RX no modo full-duplex. Portanto os campos alterados são
identificadores de capability da fila RPC, não endereços/tamanhos de RAM.
Sua interpretação é a mesma da revisão anterior; os valores não foram
transplantados, consultados no RM ou publicados.

Não se observou mudança de configuração RAM/CMA no DT. Isso não demonstra
equivalência do estado real do hipervisor/DMA, capacidade livre do pool ou
causa das recusas CMA. Este boot difere daquele dos ensaios concluídos; uma
captura futura de eventos explicará o intento futuro, não provará a causa
retrospectiva dos dois NULL antigos.

## Estado do runner e próximo limite

A autorização desta etapa cobriu **somente captura/comparação**. O módulo
diagnóstico não foi carregado. O runner ainda exige o hash anterior
`94146e12…`; **não foi trocada a âncora ou relaxada a checagem**.
Os intentos 01–04 e guards consumidos permanecem preservados.

É possível agora preparar uma revisão com o **novo hash bruto exato** e
testar a recusa do hash anterior. Um novo intento instrumentado de 28 MiB
exige escopo explícito; a captura não dispara nem autoriza automaticamente
a carga. Sem retry, mudança de GFP/tamanho, payload ou salto.

Evidência: `private-diagnostics/dtb-anchor-capture-02/` e guard de captura 02.
Suíte anterior mantida: 94 grupos, zero falhas/skips; nenhuma nova contagem
host por executar a captura ou análise. Sem commit/push.
