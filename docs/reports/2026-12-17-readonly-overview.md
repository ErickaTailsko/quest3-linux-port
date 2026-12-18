# Quest 3 — metadados de plataforma, IOMMU e controladores DMA

## 18/12 — identificação dos três controladores

A análise local cruzou os vínculos OF da coleta de membros com o DT06 e o
modelo preparado. Os dois controladores de 18 canais são Qualcomm GPI.
O de 31 canais é o Qualcomm BAM v1.7.0: `num-channels` declara 31 e
`qcom,controlled-remotely` está presente. O único consumidor habilitado
declarado para esse BAM é o controlador SLIMbus NGD, com referências RX e TX.
Os sete consumidores GPI habilitados também declaram pares TX e RX.

Nos dois DTs, `bam_remote_mem` e `slimbus_remote_mem` são recursos `reg`
distintos e adjacentes de 4 KiB cada, contidos no intervalo do barramento.
`drivers/dma/qcom/bam_dma.c` e `drivers/slimbus/qcom-ngd-ctrl.c` procuram
esses recursos por nome. Sua presença não depende de uma referência
`memory-region`. A declaração não confirma uso em execução, acesso à CMA
padrão ou disponibilidade dessas regiões para o porte.

Em `drivers/dma/dmaengine.c`, `in_use` expõe `client_count`. Os campos
`memcpy_count` e `bytes_transferred` somam contadores por CPU. Não foi
confirmada a atualização desses contadores nos caminhos GPI e BAM; valores
zero não demonstrariam ausência de tráfego. Esta revisão usou apenas os
arquivos locais, sem uma nova consulta ao Quest.

## 18/12 — membros dos grupos IOMMU, USB e canais DMA

`trim5-group-members-01`: uma consulta autorizada de leitura via `su -c`
existente. UID 0, kernel esperado, Android iniciado, mesmo boot nos extremos,
retorno remoto zero e stderr vazio. Nove arquivos privados conferidos.
`quest3/layout-review/trim5_group_members.py` reanalisa a coleta sem ADB,
compara os caminhos OF com DT06 e o modelo e não imprime identificadores.

- 45 grupos (36 `DMA`, 5 `identity`, 4 `unmanaged`), com 47 membros:
  43 grupos unitários e dois de dois membros. Todos os vínculos de retorno
  conferiram. Os 47 caminhos OF distintos existem nas duas árvores.
- 46 membros são clientes diretos: 36 padrões e dois `atomic` em `DMA`,
  cinco `disabled` em `identity` e três `fastmap` em `unmanaged`.
  O outro membro `unmanaged` tem ancestral com `iommu-map` e referência
  de grupo com política `fastmap`. Essa associação não resolve o mapeamento
  indireto em execução. Nove dos 55 clientes diretos não foram vistos.
- O DWC3 foi o único membro do seu grupo `DMA`. Dos 67 canais da classe
  DMA, dois controladores de 18 canais cada têm grupos `DMA` distintos
  entre si e do DWC3, embora o provedor declarado seja comum. O controlador
  dos outros 31 canais não mostrou vínculo de grupo e não tem `iommus`
  direto no DT. Isso não estabelece bypass ou ausência de proteção.
- Uma referência direta `memory-region` entre os 47 membros aponta a
  uma reserva `reusable` diferente da CMA padrão. Não exclui uso implícito
  de CMA, mapeamentos ativos ou outros escritores.

A comparação usa nomes de nós, não uma nova captura integral do DT vivo.
O levantamento é sequencial, não atômico. Nenhuma tabela de tradução,
atividade de canal ou exclusão física de DMA foi verificada.

## 18/12 — política Qualcomm e grupos observados

`python3 quest3/layout-review/trim5_iommu_policy.py` compara DT06 e modelo,
confere as configurações e revalida a resposta privada já coletada. Não
acessa o aparelho. Ambos os provedores são compatíveis com `qcom,qsmmu-v500`.
`ARM_SMMU` e `QCOM_IOMMU_UTIL` são módulos no stock e integrados no trim5.
Os dois perfis habilitam `IOMMU_IO_PGTABLE_FAST`.

Modelo condicional da função `qsmmuv500_def_domain_type` do código local:
aplicar a política do nó `qcom,iommu-group` quando referenciado (dois
clientes), senão a do próprio cliente. Contar cada nó habilitado com
`iommus` direto e provedor disponível uma vez, independentemente do número
de referências. Os dois DTs deram os mesmos resultados por cliente.

| Modo do DT | Clientes | Tipo solicitado pelo caminho analisado |
|---|---:|---|
| padrão | 41 | DMA |
| atomic | 4 | DMA |
| disabled | 5 | identity |
| fastmap | 4 | unmanaged |
| bypass | 1 | unmanaged |

O DWC3 declara `atomic`: a previsão `DMA` coincide com a observação pelo
vínculo USB. Os **55 clientes** não correspondem individualmente aos
**45 grupos** observados. A política solicitada pode ser conciliada com
outras no mesmo grupo (`probe_get_default_domain_type` em `iommu.c`).
A contagem não cobre clientes indiretos via `iommu-map`. As duas contagens
de cinco não identificam quais dispositivos pertencem aos grupos `identity`.

O comentário do driver Qualcomm descreve clientes que alocam outro domínio
e uma restrição de bypass pelo hipervisor. Isso não comprova a configuração
do hipervisor do Quest. Não interpretar `identity` como prova de acesso
direto nem de bloqueio. `unmanaged` também não determina uma única política.

Dos 55 clientes, 38 têm `qcom,iommu-dma-addr-pool`, que descreve espaço
de endereçamento DMA, não uma concessão de RAM. Nenhum declara `memory-region`
no mesmo nó; nove ficam abaixo de nós que a declaram. A hierarquia não
prova que os filhos usem essas reservas. Continuam desconhecidos os membros
dos grupos físicos, os mapeamentos ativos e a exclusão de escritas externas.

## 18/12 — complemento privilegiado, somente leitura

`trim5-domain-privileged-01`: uma consulta via `su -c` existente. UID 0,
kernel stock esperado, boot concluído e identificador estável nos extremos.
Retorno remoto zero, stderr vazio, oito arquivos privados verificados.

Os 45 grupos apresentaram tipo de domínio padrão legível: **36 `DMA`,
5 `identity`, 4 `unmanaged`**, nenhum `blocked` ou `unknown`. Pelo vínculo
do UDC `dwc3`, o tipo padrão foi `DMA`. Essa leitura específica não é um
46º grupo. O total coincide com a consulta sem root, sem comparação de
identificadores individuais entre sessões.

`type` descreve `default_domain`, não a tabela de traduções em uso.
Os cinco grupos `identity` não comprovam acesso a uma página específica.
`unmanaged` não significa ausência de tradução. A consulta não mediu
tráfego nem demonstrou exclusão de escritas DMA.

O dispositivo Gunyah estava vinculado a `gh-watchdog` e o atributo `disable`
retornou `0`: o driver se declarava habilitado. Isso não mede a contagem
do temporizador no hipervisor ou sua continuidade durante uma transição.

## 18/12 — tipos de domínio e indicador Gunyah

`trim5-domain-readonly-01`: uma consulta sem root, com boot estável,
retorno remoto zero e stderr vazio. Os 45 grupos eram visíveis, mas a
leitura de `type` não produziu valor em nenhum deles nem pelo vínculo
do UDC. O vínculo `gh-watchdog` foi confirmado, mas a leitura de `disable`
também não produziu valor. O coletor não distingue ausência de atributo de
restrição de acesso. Não interpretar indisponibilidade como domínio
`blocked` ou watchdog desligado.

No código local, `type` descreve o domínio padrão, não os mapeamentos em
uso. O registro de 16/11 com `disable=0` indica que o driver se declarava
habilitado naquela ocasião; não mede a atividade atual do temporizador.

## 18/12 — confirmação de plataforma no boot observado

`trim5-platform-readonly-01`: uma sessão ADB de leitura, UID 2000, kernel
stock esperado, Android com boot concluído, identidade de boot igual nos
extremos, retorno remoto zero e stderr vazio.

- CPUs possíveis, presentes e online 0–5, mesma máscara online no fim.
  As 24 combinações de nível, tipo e CPUs que compartilham cada cache
  coincidiram com o levantamento anterior. Tamanho de linha indisponível.
- 45 entradas visíveis de grupos IOMMU e 67 na classe DMA. São contagens
  de sysfs, não de transferências ativas, nem prova de isolamento.
- Um UDC com driver `dwc3`. Estado e velocidades não confirmados.
- O dispositivo de plataforma Gunyah estava vinculado a `gh-watchdog`.
  Uma entrada na classe watchdog; vínculo dessa entrada, identidade e
  estado do temporizador não confirmados.
- Pstore montado. `stat` retornou arquivo não encontrado para
  `console-ramoops-0` e `pmsg-ramoops-0`. Nenhum conteúdo de log lido.
  Não permite distinguir perda na reinicialização de consumo anterior.

Uma sessão ADB como shell (UID 2000), kernel esperado, boot concluído e
identificador estável nos extremos. Conclusão confirmada, sem stderr.
Evidência privada: `trim5-readonly-overview-01`. Sem alteração de estado
solicitada, sem conteúdo de logs ou endereços de memória.

- CPUs possíveis, presentes e online: 0–5. A máscara online coincidiu no
  início e fim; não foi monitorada continuamente. Nenhuma CPU foi desligada.
- Quatro índices por CPU: L1 dados, L1 instruções, L2 unificado e L3
  unificado. `shared_cpu_list` indica apenas a própria CPU nos três primeiros
  e 0–5 no L3. Capacidade e tamanho de linha indisponíveis nessa consulta.
  A topologia não prova coerência, publicação até PoC ou estado de instruções.
- MemTotal 7.943.148 KiB, MemAvailable 3.455.720 KiB, CmaTotal 405.504 KiB,
  CmaFree 1.548 KiB. São agregados instantâneos. Não identificam o pool
  padrão, páginas migráveis ou a maior extensão contígua. Não houve alocação.
- As 133 entradas de `/proc/self/maps` são do processo que fez a contagem.
  Não houve confirmação de entradas System RAM em `/proc/iomem` nem leitura
  de PTE/MAIR de destinos físicos.
- 45 entradas visíveis em `iommu_groups`, uma em `udc` e uma em `watchdog`.
  A listagem não demonstra atividade, isolamento ou inatividade de DMA.
  Estado e velocidades do caminho UDC consultado indisponíveis. A propriedade
  USB não confirmou ADB; a sessão ADB em si concluiu normalmente.
- Pstore montado, listagem indisponível; `stat` respondeu arquivo não
  encontrado para `console-ramoops-0` e `pmsg-ramoops-0`. Não demonstra
  ausência de outros registros, causa da perda ou retenção entre boots.

## Comparação offline das dependências

`python3 quest3/layout-review/trim5_dependencies.py` usa o DT06 arquivado
e o modelo preparado. As referências resolvidas, argumentos e condições
de `status` dos dois extremos e seus ancestrais coincidiram.

| Propriedade | Referências | Destinos distintos | Referências com extremos habilitados |
|---|---:|---:|---:|
| iommus | 103 | 2 | 99 |
| dmas | 50 | 3 | 16 |
| memory-region | 27 | 24 | 27 |
| iommu-map | 2 | 1 | 2 |

As 182 referências não são 182 dispositivos. A contagem de 45 grupos IOMMU
no Android não é diretamente comparável. Das 27 referências a reservas,
14 apontam para regiões `reusable` e 13 para regiões `no-map`. A reserva
CMA padrão declarada tem 32 MiB. Há uma referência explícita a ela via
`memory-region`, de `qcom,iommu-dma`. Outros usuários podem recorrer à
reserva padrão implicitamente. Ver [revisão anterior](2026-12-04-default-cma-consumers-review.md).

O pedido de 24 MiB para a Image corresponde a 75% da capacidade nominal
dessa reserva, não dos 396 MiB agregados. Não há medição de disponibilidade
contígua no boot atual. A análise estática não comprova mapeamentos ativos,
ausência de transações DMA ou que o DT06 continua sendo o DT do boot atual.

## 18/12 — controladores DMA e reservas com vários consumidores

`python3 quest3/layout-review/trim5_dma_routes.py` compara os dois DTs
arquivados e segue `dmas` do cliente até o controlador e `iommus` do
controlador até o provedor. Cada referência `dmas` conta uma vez, mesmo
quando o controlador declara vários especificadores. A disponibilidade
considera `status` dos nós e de seus ancestrais.

Oito clientes têm 16 referências com ambos os extremos habilitados.
Das 16, **14** chegam a dois controladores com ligação direta a um provedor
IOMMU habilitado. Esse mesmo provedor aparece na subárvore USB. As outras
**duas** chegam a um terceiro controlador sem `iommus` direto. Esse recorte
não resolve caminhos indiretos, `iommu-map` ou configurações do firmware.
Provedor comum não comprova domínio compartilhado; propriedade ausente
não comprova acesso sem tradução.

Das 24 reservas referenciadas, três têm mais de um nó consumidor distinto:
uma `reusable` e duas `no-map`. A CMA padrão tem apenas um consumidor
explícito. Nenhum dos 27 vínculos `memory-region` parte de um nó que
também declare `iommus` diretamente. Não se pode deduzir quais dispositivos
acessam uma reserva a partir dessas duas propriedades no mesmo nó.

## 18/12 — coerência DMA declarada e escolha do dispositivo USB

`python3 quest3/layout-review/trim5_dma_coherence.py` confere a configuração
trim5 e compara a origem de `dma-coherent` para cada nó do DT06 e do modelo.
Os dois têm 43 declarações diretas e as mesmas origens. O trim5 não ativa
`OF_DMA_DEFAULT_COHERENT`. A busca de `drivers/of/address.c` segue os pais
se faltar a propriedade local. O verificador rejeita uma busca que precisaria
seguir uma interconexão `dma-mem`, ausente nos arquivos examinados.

| Conjunto habilitado | Direta | Herdada | Ausente |
|---|---:|---:|---:|
| Clientes distintos com `iommus` | 38 | 0 | 17 |
| Controladores referenciados por `dmas` | 2 | 0 | 1 |
| Referências `dmas`, pela propriedade do controlador | 14 | 0 | 2 |

O pai MSM não declara nem herda coerência. O filho DWC3 declara
`dma-coherent` e não especifica `linux,sysdev_is_parent`. No caminho padrão
de `drivers/usb/dwc3/core.c`, isso seleciona o próprio filho como `sysdev`.
`gadget.c` usa esse dispositivo para mapear requisições e alocar descritores.
O ajuste de máscara DMA pelo MSM limita o endereçamento e não é uma
declaração de coerência de cache.

No caminho de plataforma (`drivers/base/platform.c`, `drivers/of/device.c`),
o resultado de `of_dma_is_coherent` chega a `arch_setup_dma_ops` em
`arch/arm64/mm/dma-mapping.c`. As rotinas genéricas de sincronização em
`drivers/iommu/dma-iommu.c` retornam sem chamar `arch_sync_dma_for_*`
quando `dev_is_dma_coherent` é verdadeiro. Não foi observado qual conjunto
de operações o trim5 selecionaria no hardware. A coerência declarada para
buffers USB não prova publicação da Image, initramfs e DT até o ponto de
coerência, nem exclui escritas DMA externas.
