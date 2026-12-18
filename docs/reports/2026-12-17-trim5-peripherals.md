# Trim5 — evidências para o primeiro boot físico

## 18/12 — barramento e interrupção declarados para Gunyah

No DT06 e no modelo preparado, o nó `qcom,gh-watchdog` está sob um nó
habilitado compatível com `qcom,gunyah-hypervisor` e `simple-bus`. A tabela
padrão de `drivers/of/platform.c` inclui `simple-bus`. A declaração contém
uma interrupção com três células cujo controlador é `arm,gic-v3`.
`trim5_peripherals.py` confere os dois caminhos e as opções de plataforma
OF, OF_IRQ, IRQ_DOMAIN, ARM_GIC_V3 e GUNYAH_DRIVERS no trim5.

No código local, `gh_wdt_probe` chama `qcom_wdt_register`; no caminho normal
o núcleo Qualcomm consulta a primeira interrupção via `platform_get_irq`.
Os dados declarados são compatíveis com esse requisito. A criação efetiva
do dispositivo, o vínculo, a resolução da IRQ e a resposta do hipervisor
continuam sem comprovação no trim5. Os módulos não foram carregados.

## 18/12 — ferramentas de inspeção em QEMU

O BusyBox de inspeção preserva os 27 applets do original e acrescenta
`modinfo` e `lsmod`. Não inclui `insmod`, `modprobe` ou `rmmod`. O primeiro
build foi rejeitado por diferença no sysroot da configuração. O segundo
explicitou o sysroot padrão usado pelo script de compilação, conferiu as
opções e produziu o mesmo SHA-256 do executável. O BusyBox físico original
não foi substituído.

Em `trim5-watchdog-metadata-vm-01`, os dois boots verificaram os nomes,
`vermagic`, a dependência de Gunyah no núcleo Qualcomm e os hashes dos
dois arquivos. Ambos estavam ausentes de `lsmod` e `/sys/module` durante
a consulta. O segundo boot recuperou 13.448 bytes de console do primeiro
na RAM virtual mantida pelo host. A falha `DT-role` continuou esperada.

O pacote reproduzido mede 775.010 bytes, 190 páginas e 3.230 bytes de
preenchimento até o limite de página. É um arquivo diferente do ensaio
anterior de 192 páginas. Não foi testada ativação do watchdog ou transição
física. [Reprodução](../../quest3/usb-trim/README.md).

## 18/12 — vínculo histórico no Android e dependências do trim5

A revisão dos registros privados de **16/11/2026** confirmou o vínculo
do dispositivo de plataforma do hipervisor com `gh-watchdog`. A consulta
à lista de módulos daquele levantamento mostrou `gh_virt_wdt`,
`qcom_soc_wdt` e `qcom_wdt_core` como `Live`. Os dois primeiros constavam
como usuários do núcleo. As consultas têm comandos, códigos de saída e
hashes conferidos separadamente. Não constituem amostra simultânea.
`Live` não confirma vínculo do driver SoC com hardware. O vínculo Gunyah
não identifica a entrada genérica de classe observada em dezembro, nem
determina se o temporizador estava ativo ou qual supervisor está ativo hoje.

No host, `depmod` examinou cópias temporárias dos dois módulos trim5
selecionados pelo DT06 contra `vmlinux.symvers` da mesma compilação.
O índice confirmou a dependência de `gh_virt_wdt` em `qcom_wdt_core`,
sem aliases OF. Sem o núcleo, houve quatro avisos de símbolos ausentes
mesmo com código de saída zero. O verificador rejeita diagnósticos ou
índice incompleto. A experiência não testou carregamento, vínculo no
trim5 nem a necessidade do módulo SoC no aparelho. Evidência privada:
`trim5-watchdog-index-01`.

O conjunto atual não oferece confirmação suficiente para iniciar a transição.
O ensaio combinado usa a imagem **virtual**, distinta do trim5 físico.

| Frente | Evidência confirmada | O que falta no Quest |
|---|---|---|
| Logs | Relatório de 18.550 bytes recuperado na VM; no Quest, console não encontrado aos 9,80 s | Recuperar um registro identificável de falha antes do USB ou após reset |
| Cache | Quatro execuções cruzadas corretas na VM; DminLine e CWG de 64 bytes no Quest | Demonstrar publicação dos dados até PoC e visibilidade das instruções |
| Mapeamentos | Seis VMAs da VM verificadas; headers ARM64 conferidos | Validar atributos físicos e aliases de toda a extensão em concessões vigentes |
| DMA | 182 referências comparadas entre DT06 e modelo | Demonstrar ausência de escritores externos nas áreas durante a transição |
| CPUs | Seis leitores da VM, 18 hashes; seis CPUs online nas amostras do Quest | Confirmar estado e coordenação das secundárias na transição |
| Watchdog e USB | Inventário estático abaixo | Identificar o supervisor em operação e comprovar continuidade de supervisão e USB real |

## Auditoria offline do conjunto físico

`python3 quest3/layout-review/trim5_peripherals.py` verifica os arquivos
locais fixados por hash, sem comunicação com o aparelho. No DT06 e no modelo,
o controlador USB e seus filhos têm as mesmas 19 referências diretas analisadas:
5 clocks, 1 reset, 4 extremos de interconexão, 4 interrupções estendidas,
1 alimentação, 1 IOMMU, 2 PHY e 1 interrupção comum. Todos os extremos
estão habilitados segundo `status` e ancestrais. Dessas referências, a de
IOMMU já faz parte do levantamento anterior. Foram localizadas 13 strings
de compatibilidade na Image e nove componentes USB ou provedores em
`modules.builtin`. Isso não demonstra vínculo dos drivers ou enumeração.

O nó `qcom,gh-watchdog` tem uma referência de interrupção e está habilitado
nos dois DTs. As configurações stock e trim5 indicam `GH_VIRT_WATCHDOG=m`,
`QCOM_SOC_WATCHDOG=m`, `SOFT_WATCHDOG=y` e `WATCHDOG_SYSFS` desativado.
`gh_virt_wdt` não consta em `modules.builtin`; não há módulos no initramfs
mínimo. Assim, o conjunto Image + initramfs examinado não fornece o driver
Gunyah como parte do boot inicial. O watchdog de software não comprova
cobertura equivalente. A única entrada em `/sys/class/watchdog` observada
no Android não identifica seu proprietário nem seu estado. Tampouco se pode
concluir que o firmware reiniciaria o equipamento.

## Consulta autorizada no Quest — metadados 01

Uma sessão como shell, kernel esperado, identificador de boot estável entre
início e fim, status remoto zero e stderr vazio. O host conferiu 16 campos
na resposta. Não se comparou o identificador com o de consultas anteriores.
Nenhuma abertura de `/dev/watchdog` ou alteração de estado. Evidência privada:
`trim5-peripheral-metadata-01`.

- UDC: uma entrada, `device/driver` aponta para `dwc3` e `device/subsystem`
  para `platform`. Vínculo de módulo indeterminado. `state`, `current_speed`
  e `maximum_speed` retornaram permissão negada. O vínculo observado no
  Android não confirma enumeração ECM com o kernel trim5.
- Watchdog: uma entrada. Os links de driver, módulo e barramento não
  forneceram nomes. `state`, `identity`, `timeout` e `nowayout` retornaram
  arquivo não encontrado. Isso é compatível com `CONFIG_WATCHDOG_SYSFS`
  desativado (`drivers/watchdog/watchdog_dev.c`), mas não identifica o
  fornecedor, o estado ou o prazo de supervisão. O driver Gunyah local
  chama `qcom_wdt_register`; não atribuir a ele a entrada de classe
  observada apenas por contagem.

## Caminhos de registro e controle em QEMU

`drivers/watchdog/softdog.c` chama `watchdog_register_device`; o núcleo
genérico em `drivers/watchdog/watchdog_dev.c` cria a entrada de classe e
condiciona os grupos de atributos a `CONFIG_WATCHDOG_SYSFS`. Já
`drivers/virt/gunyah/gh_virt_wdt.c` e `drivers/soc/qcom/qcom_soc_wdt.c`
chamam `qcom_wdt_register`, de `drivers/soc/qcom/qcom_wdt_core.c`. Nesse
caminho local foram encontrados atributos próprios do dispositivo de
plataforma, não um registro pela mesma API de classe genérica.

`CONFIG_QCOM_WDT_CORE=m` nas duas configurações. `qcom_wdt_core`,
`gh_virt_wdt` e `qcom_soc_wdt` não estão na lista de componentes integrados
do trim5 nem no initramfs mínimo. `softdog` está integrado. Não se deve
inferir do conteúdo do conjunto trim5 quais módulos o Android carregou.

Em `trim5-watchdog-class-01`, dois boots QEMU da Image trim5 com initramfs
de diagnóstico registraram inicialização do `softdog` e uma única entrada
virtual sem link `device` e sem `state`, `identity`, `timeout` ou `nowayout`.
O teste examinou somente metadados sysfs. A observação é compatível com
uma entrada genérica sem os módulos Qualcomm. Não estabelece que a entrada
do Quest seja a mesma, nem que exista supervisão ativa. A ausência de um
link na VM não equivale a uma consulta inconclusiva pelo shell Android.

O segundo boot conferiu o SHA-256 dos 13.198 bytes do console anterior,
incluindo o diagnóstico e a falha esperada `DT-role` da VM. A RAM foi
preservada pelo host; esse resultado não demonstra retenção no Quest.

## Compatibilidade estática dos módulos trim5

Em `trim5-watchdog-build-01`, uma cópia isolada do build trim5 produziu
os três módulos com Kbuild. Image, configuração e `vmlinux.symvers`
coincidem por SHA-256 com o build original. Houve um aviso de qualificador
`const` ao compilar a ferramenta de host `modpost.c`; a ligação terminou
com sucesso. Não foram alterados a Image ou o initramfs mínimo.

`python3 quest3/layout-review/trim5_watchdog_abi.py` compara os símbolos
indefinidos do ELF, registros `__versions` (incluindo `module_layout`),
CRCs, provedores, `depends`, `vermagic` e flags de proteção registradas.

| Módulo | Registros do kernel | Registros do núcleo Qualcomm | Nós DT compatíveis habilitados |
|---|---:|---:|---:|
| `qcom_wdt_core` | 77 | 0 | não se aplica |
| `gh_virt_wdt` | 6 | 4 | 1 |
| `qcom_soc_wdt` | 8 | 4 | 0 |

Os 99 registros são contados por módulo, não como símbolos únicos. Tanto
DT06 quanto o modelo preparado declaram `qcom,gh-watchdog`, sem
`qcom,msm-watchdog`. Nenhum dos três ELFs apresentou `alias=of:` no
`.modinfo`. As strings de compatibilidade e os registros coincidentes não
demonstram carregamento automático, vínculo em execução ou atividade.
Os binários são para a release trim5, não para o Android em execução.
O conjunto inicial permanece sem os módulos. Nove controles negativos
exercitam versões, duplicatas, conjuntos de importação e provedores.

## Ensaio de empacotamento em QEMU

`trim5-watchdog-files-01` utilizou a Image trim5 original e um initramfs
exclusivo de diagnóstico. Os arquivos `qcom_wdt_core` e `gh_virt_wdt`
foram lidos como dados. Houve quatro SHA-256 corretos em dois boots.
O segundo recuperou 13.436 bytes do console anterior na RAM virtual
preservada pelo host. Ambos chegaram à falha esperada `DT-role`.
Cinco controles locais rejeitaram evidências alteradas ou incompletas.

O arquivo compactado, reproduzido byte a byte com a mesma base diagnóstica,
mede 785.433 bytes (192 páginas de 4 KiB), ante 595.037 bytes (146 páginas)
do original. Sobram 320 páginas na hipótese de uma concessão de 2 MiB.
Essa conta não cobre a memória necessária à descompactação. O pacote
não substitui o candidato físico: tamanho, hash, fim exclusivo do initrd
e limites das páginas preparadas são específicos de cada arquivo.

## Limites de memória do diagnóstico e dependências de inicialização

O `--list` do BusyBox ARM64 original em QEMU user enumerou 27 applets,
sem `insmod`, `modprobe`, `depmod`, `modinfo` ou `lsmod`. O init mínimo
não solicita carregamento. Não há evidência de inicialização do núcleo
Qualcomm ou do driver Gunyah por esse pacote.

O [ensaio de memória](../../quest3/virt-ecm/README.md) verificou 785.433
bytes de dados e 999 bytes de preenchimento, total de 786.432 bytes. O
limite exclusivo do arquivo é diferente do limite das páginas. A estimativa
para as três áreas passa de 6.237 para 6.283 páginas (25.735.168 bytes).
Sob a hipótese de linhas de 64 bytes, arredondar apenas o arquivo deixa
960 bytes do último bloco de páginas fora da cobertura. A contenção
aritmética foi verificada para seis hipóteses de linhas de 64 a 2.048 bytes.
Não foi executada manutenção de cache. A VM de ensaio usou um initramfs
externo de 3.015.851 bytes, maior que 2 MiB, exclusivamente no QEMU.
