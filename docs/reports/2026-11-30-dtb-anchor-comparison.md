# DT atual comparado — diferença em capabilities do hipervisor

## Resultado

**Captura autorizada concluída e divergência localizada.** O DT atual tem
698.964 bytes, abaixo do limite de 1 MiB, com mesmo boot nos checkpoints
anterior/posterior. Seu SHA corresponde ao observado no preflight 02:
`94146e12b63c956f21c66601eac354044702d0d520e25d93f693e6088ea64741`.

Não houve transferência, carga de módulo, alteração no DT ativo, alocação ou
operação de boot. O arquivo bruto, DTS decodificados, boot ID e valores de
capabilities permanecem **privados**.

## Comparação completa com a captura existente

Base: `private-diagnostics/memory-maps-20261117T101933Z/live.dtb`, SHA
`7b377234c27f8c4c0d3ba8f48a1502e5aaff5f85ec476d8e90dc4ca22aca5077`.

| Item | Resultado |
|---|---|
| Tamanho de ambos | 698.964 bytes |
| Nós de ambos | 4.366 |
| Header FDT, memreserve e boot CPU | Idênticos |
| Memória e reserved-memory | Todos os nós/propriedades idênticos |
| `/reserved-memory/linux,cma` | Todas as propriedades idênticas |
| Outros 4.365 nós/propriedades | Idênticos byte a byte |
| Nó que mudou de nome | `/hypervisor/qcom,resource-manager-rpc@<capability-id>` |
| Propriedade que mudou nesse nó | Somente `reg`, 16 bytes |
| Outras propriedades desse nó | Idênticas, incluindo compatibles, IRQs e configuração de filas |
| Diferenças no blob bruto | 30 bytes, confinados ao sufixo unit-address e aos 16 bytes de reg |

O primeiro passe por caminhos identifica remoção/adição do nome desse único
nó. O pareamento foi revisado explicitamente, não tomado como equivalência por
ter o mesmo prefixo: conjunto de propriedades igual e apenas reg diferente;
nenhuma outra propriedade/nó apresenta diferença.

Como checagem adicional local, clones dos blobs foram comparados após zerar
somente os dois spans exatos: sufixo do nome (16 bytes) e valor reg (16 bytes).
Os blobs inteiros então coincidem, incluindo padding, strings e tokens.
Isso é um controle da localização das diferenças, **não normalização usada
para aceitar DTs no runner**. Nenhum DT reescrito foi enviado ao aparelho.

O parser FDT existente e o dtc local aceitaram ambos. Dtc emitiu 164 warnings
em cada um, com contagem por categoria igual; isso não é DT sem warnings,
aprovação de boot ou demonstração de equivalência de hardware.

## Interpretação fonte: reg aqui não é intervalo de RAM

No pai `/hypervisor`, address-cells=2 e size-cells=0. O campo reg contém dois
u64. O unit-address de cada captura corresponde ao primeiro desses valores.
Não aplicar a interpretação de dois pares PA/tamanho usada em nós de memória.

Fonte kernel local, revisão
`dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`:

- `drivers/virt/gunyah/gh_rm_core.c:1467–1482`: driver casa por compatible
  `qcom,resource-manager-1-0` e chama gh_msgq_probe com label RM.
- `drivers/virt/gunyah/gh_msgq.c:640–659`: lê reg por índice u64 em `capid` e o
  fornece a gh_msgq_populate_cap_info.
- Mesmo arquivo, `662–687`: no modo full-duplex, índice 0 configura TX e índice
  1 configura RX. A propriedade full-duplex está presente e não mudou.

Portanto, a divergência observada é nos **identificadores de capability TX/RX
da fila RPC**, e no nome associado ao primeiro identificador. Não foi
observada alteração de RAM/CMA/reservas nas propriedades do DT.

Isso não prova que os identificadores sejam aleatórios, que mudem em todo
boot, ou que o estado real do hipervisor/DMA seja equivalente. Também não
autoriza transplantar capabilities, consultar o RM, remover mem_buf ou fazer
shutdown de drivers. O ensaio CMA não usa diretamente esses IDs.

## Âncora do runner, sem relaxamento da checagem

`quest3/cma-small-allocation/dtb-anchor-review.json` registra hashes, escopo e
conclusão sem valores privados. O runner agora exige o **novo hash bruto
exato**, e registra a âncora esperada no journal de futuros intentos.
Não aceita dois hashes, não ignora `/chosen` ou `/hypervisor`, não recebe hash
arbitrário por argumento e não normaliza capabilities em runtime.

O teste do runner confirma que o hash anterior ainda provoca parada antes de
mkdir/transferência; nova diferença deve parar também. Os registros/guards dos
intentos 01/02 não foram editados nem reutilizados. O .ko e seu hash permanecem
inalterados. Controlador antigo de identidade continua desarmado.

## Escopo e próximo incremento

A autorização desta etapa foi **somente para captura read-only e comparação**.
Não houve nova tentativa de carga depois da captura. A comparação permite
preparar um novo preflight do mesmo ensaio 2 MiB, com nova intenção e consentimento
apropriado, sujeito a root/kernel/config/DT exatos e demais guards; não demonstra
capacidade disponível de 32 MiB, posse, publicação de cache ou handoff.

Suíte completa: 82 grupos, zero falhas/ignorados; regressões ampliadas no grupo
existente do runner, nenhum grupo novo. B0 do leaf PENDING; ~40% subjetivo.
Evidência: `private-diagnostics/dtb-anchor-capture-01/`.
Sem rebuild do .ko, mudanças de driver/loader, reset, flash, commit ou push.
