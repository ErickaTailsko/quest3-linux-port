# USB ECM e console serial em QEMU ARM64

## Tráfego durante a leitura em seis CPUs virtuais

```sh
python3 quest3/virt-ecm/diagnostic_layout.py --profile metadata --overlap --out private-diagnostics/vm-overlap-new
```

O receptor CDC confere os 16 blocos de 4 KiB antes de responder. O primeiro
ensaio (`virt-ecm-overlap-01`) só constatou que os seis processos ainda não
tinham terminado. O segundo (`virt-ecm-overlap-02`) também comparou a posição
do descritor 3 de cada leitor antes do envio e depois da resposta, conferindo
dispositivo e inode de `Image.view`. O menor avanço foi 3.481.600 bytes.
O teste depende da ordem de abertura do BusyBox e do escalonamento da VM.
Uma amostra sem avanço ou com arquivo já fechado é inconclusiva e falha.

Os 18 hashes e quatro execuções passaram. O host reconstruiu 18.751 bytes
de relatório pela serial. A amostra de 65.536 bytes é verificada dentro da
VM, separadamente do relatório. As medições delimitam uma janela que inclui
o envio e a resposta, sem provar simultaneidade ciclo a ciclo ou DMA físico.

## Perfil de inspeção com 190 páginas

```sh
python3 quest3/virt-ecm/diagnostic_layout.py --profile metadata --out private-diagnostics/vm-layout-metadata-new
```

`metadata` exige o pacote de `trim5-watchdog-metadata-vm-01`; o padrão
`files` mantém o pacote de 192 páginas. Cada perfil exige seu próprio
manifesto, relatório, tamanho e hash. O teste lê o pacote como dados na VM;
o initramfs externo do ensaio não é o arquivo avaliado.

`virt-ecm-metadata-layout-01`: 775.010 bytes, cauda de 3.230 bytes e
778.240 bytes após arredondamento. Total com Image e DT sintéticos:
6.281 páginas (25.726.976 bytes). Considerar apenas o tamanho do arquivo
arredondado a 64 bytes omitiria 3.200 bytes da extensão do initramfs.
Seis leitores confirmaram 18 hashes, quatro execuções cruzadas passaram
e o host conferiu 18.697 bytes de relatório. Os perfis não são intercambiáveis.
O initramfs externo do ensaio tem 3.005.380 bytes, exclusivamente para QEMU.

## Conteúdo real do arquivo de diagnóstico no ensaio de memória

`python3 quest3/virt-ecm/diagnostic_layout.py --out private-diagnostics/vm-layout-new`
usa o arquivo compactado de `trim5-watchdog-files-01` como **dados** na
VM ECM. Image e DT continuam representados por padrões sintéticos. O
initramfs externo da VM inclui ferramentas de teste, não é o arquivo medido
e não se destina ao Quest.

Em `virt-ecm-diagnostic-layout-01`, a comparação apenas do bloco preenchido
não diferenciou o arquivo original da versão sem o último byte zero. A
tentativa 02 exige leitura de tamanho exato seguida de EOF, SHA-256 antes
do preenchimento e hashes independentes das páginas inteiras. O verificador
rejeita a evidência incompleta da tentativa 01 neste modo. Os seis leitores
da tentativa 02 confirmaram 18 hashes; o host recuperou 18.697 bytes via
ECM virtual e serial. Os quatro testes de execução cruzada passaram.

## Ensaio combinado

`python3 quest3/virt-ecm/readers.py --combined --out private-diagnostics/virt-ecm-combined-new`
executa no mesmo boot com seis CPUs e MTE off os testes de atributos,
leitura dos três arquivos sintéticos e execução cruzada. A transferência
ECM ocorre depois desses testes. Em `virt-ecm-combined-01` o host verificou
18 hashes, seis VMAs, quatro retornos de `exec` e 18.550 bytes de relatório.
Não exercita DMA físico, watchdog Gunyah ou retenção entre boots.

## Seis leitores e inventário estático do Quest

```sh
python3 quest3/virt-ecm/readers.py --out private-diagnostics/virt-ecm-readers-new
python3 quest3/layout-review/trim5_inventory.py
```

O primeiro comando inicia seis CPUs virtuais com MTE desligado. Cada leitor
confere sua afinidade antes e depois da barreira de partida, depois executa
o `sha256sum` do BusyBox sobre os três arquivos tmpfs. O host exige 18
resultados em ordem e compara com os padrões calculados independentemente.
Isso não exige execução simultânea no host nem desliga CPUs.

Na tentativa 01 o kernel informou supressão de oito linhas por limitação de
frequência. Só 10 resultados chegaram via `/dev/kmsg`, apesar do transporte
íntegro. O verificador rejeitou a amostra. Na tentativa 02 os resultados
foram anexados ao `dmesg` a partir de um arquivo tmpfs separado antes do
envio por ECM. Os 18 hashes foram confirmados em 18.298 bytes de diagnóstico.
O problema de frequência observado na VM não explica a ausência do console
anterior no Quest. O arquivo tmpfs não persiste após reset.

O segundo comando exige o DT06 privado arquivado e o modelo preparado.
Os dois declaram seis CPUs via PSCI, um ramoops e as mesmas propriedades
`iommus` (58 nós), `iommu-map` (1), `dmas` (25), `dma-coherent` (43)
e `memory-region` (27). As categorias se sobrepõem e incluem nós que podem
estar inativos. A única mudança de `status` desabilita `qcom,ucsi-glink`.
Não se inferem atividade, alcance de DMA, estado do SMMU nem exclusão de
escritores a partir das declarações. A transferência ocorre após as leituras.

## Execução após escrita em outra CPU virtual

```sh
python3 quest3/virt-ecm/exec_check.py --out private-diagnostics/virt-ecm-exec-new
```

O host exige dois programas ARM64 estáticos de mesmo tamanho com uma única
diferença de um byte em `.text`. O convidado alterna A/B/A/B no mesmo inode
tmpfs, sem truncar. A cada escrita fecha o descritor, compara todo o arquivo
com a origem e executa o programa em processo filho na outra CPU virtual.
O pai e o filho verificam afinidade antes da escrita e do `exec`, respectivamente.

Em `virt-ecm-exec-01`, a CPU 0 escreveu para execução na 1 (42, 43), depois
a CPU 1 escreveu para execução na 0 (42, 43). O host recuperou 15.366 bytes
de log e rejeitou quatro alterações simuladas do relatório: retorno antigo,
CPU errada, etapa ausente e duplicação.

O caminho Linux de `set_pte_at` em `arch/arm64/include/asm/pgtable.h`
prevê `__sync_icache_dcache` para PTEs de usuário presentes, executáveis
e não especiais. `arch/arm64/mm/flush.c` condiciona a sincronização ao
estado da página. O ensaio observa apenas os resultados do `exec`: não
instrumenta essa rotina, não garante a mesma página física entre escritas
e não mede caches reais. Não comprova publicação até PoC ou entrada ARM64
fora do kernel em execução.

## Atributos de memória no ARM64 virtual

```sh
python3 quest3/virt-ecm/attributes.py --out private-diagnostics/virt-ecm-attributes-new
```

`virt-ecm-attributes-01`: duas inicializações com a mesma Image e o mesmo
initramfs. Antes da escrita, `views.c` verifica as seis VMAs compartilhadas
em `/proc/self/smaps`, solicita `PROT_MTE` com `mprotect` mantendo as
permissões originais e confere novamente `VmFlags`. São três vistas RW e
três RO, nenhuma executável, inicialmente sem `mt`. Só o resumo vai ao log.

| MTE virtual | HWCAP2_MTE | mprotect | VMAs com mt | Log recebido |
|---|---:|---|---:|---:|
| off | 0 | 6 × EINVAL | 0 | 15.488 bytes |
| on | 1 | 6 × sucesso | 6 | 15.551 bytes |

Os três hashes das 6.237 páginas coincidiram nos dois modos e com o teste
anterior. O host rejeitou resultados trocados, ausentes, duplicados ou com
permissão de execução indevida. O teste verifica a interface Linux de VMAs,
não a aplicação de tags em cada acesso, PTE/MAIR reais nem publicação de cache.

## Diagnóstico de memória sintética

```sh
python3 quest3/virt-ecm/run.py --views --out private-diagnostics/virt-ecm-views-new
```

Na VM 03, `views.c` cria três arquivos tmpfs com 5.920, 146 e 171 páginas
de 4 KiB e dois mapeamentos compartilhados de cada arquivo (RW e RO).
Preenche as regiões com `0xa5`, grava padrões por página, zera as caudas,
compara ambas as vistas e verifica uma alteração reversível no último byte.
O BusyBox calcula SHA-256 de cada arquivo inteiro após desfazer os mapeamentos.
O host reconstrói o log vindo do receptor ECM pela serial e compara os três
hashes com os padrões gerados em Python a partir das dimensões do trim5.

Resultado `virt-ecm-views-01`: 25.546.752 bytes sintéticos, três hashes
corretos, 15.410 bytes de log recuperados. No controle negativo privado
`virt-ecm-views-negative-01`, o último byte de cada cauda permaneceu `0xa5`.
O transporte passou, mas o diagnóstico foi rejeitado. Os três hashes
corresponderam às alterações introduzidas, verificadas separadamente.
O teste usa mapeamentos de usuário na VM; não mede atributos PTE/MAIR
do Quest, contiguidade física, exclusão de DMA ou publicação até PoC.

## Comunicação ECM

**Resultado 03 — aprovado em QEMU.** PL011 registrou o boot até o BusyBox.
O par `usb0`/`usb1` enumerou em high-speed com `cdc_ether`. O emissor e o
receptor contabilizaram 15.113 bytes cada. O host reconstruiu da serial o
arquivo do receptor e verificou o SHA-256
`e74b77927a8dd7dde9125f5ce409e9b79f3931fe7619a9055acca58d579409ca`.
Contadores observados em `usb0`: 16 pacotes TX e 11 RX. São contadores da
interface, não uma medição de desempenho. Evidência privada: `virt-ecm-vm-03`.

Experimento exclusivo da VM. O host salva a saída PL011 desde o boot em
`serial.log`. Dentro do convidado, `dummy_hcd` liga o gadget configfs a um
host USB virtual. O teste move a interface `cdc_ether` para outro namespace
de rede antes de enviar o `dmesg` por TCP a partir de `usb0`. Isso evita
uma rota local entre os dois endereços. A recepção ocorre **na VM**;
o computador recebe pela serial os contadores, o SHA-256 e uma cópia em
blocos numerados do arquivo recebido. `receipt.py` rejeita lacunas, duplicatas,
comprimento incorreto e divergência de hash antes de salvar `received.log`.
A VM não tem outra placa de rede nem encaminhamento de USB físico.

O init de teste usa o trecho de configuração ECM de `usb-minimal/init`,
exige `dummy_udc.0` em vez do DWC3 e omite o teste do DT físico e o telnet.
O teste não depende de pstore. Não cobre falha anterior ao estabelecimento
do ECM no Quest, persistência de RAM, transição ARM64 ou publicação de cache.

## Primeira execução e revisão do perfil

Na VM 01, PL011 registrou o início do kernel e um pânico a 1,984 s, antes
de `/init`. A pilha incluiu `exit_usb_ep_set_maxpacket_limit` durante a
inicialização de `dummy_hcd`. O código em `drivers/usb/dwc3/dwc3-msm-ops.c`
pressupõe endpoints DWC3. O controlador simulado usa outra implementação.
Na variante virtual 02, `CONFIG_USB_DWC3_MSM` foi retirado da
configuração 01. A configuração física trim5 e as proteções foram preservadas.
O diagnóstico da VM 01 não demonstra uma falha no controlador físico.

A variante 02 não produziu `Image`. Na ligação LTO, os drivers PHY
`phy-msm-ssusb-qmp` e `phy-msm-snps-hs` incluíram as mesmas cinco
definições alternativas de `include/linux/usb/dwc3-msm.h`. O perfil 03
retira somente esses dois PHY em relação ao 02. O controlador simulado
dispensa ambos.

## Reproduzir na raiz do projeto

Usar uma árvore de saída nova, com as ferramentas de `tools/q3make`:

```sh
export Q3_OUT="$PWD/.work/trim5-virt-ecm-03"
export Q3_LOCALVERSION=-gd7102a837402-q3-virt-ecm3
mkdir -m 700 "$Q3_OUT" || exit 1
cp quest3/configs/usb-trim5.config "$Q3_OUT/.config"
.work/kernel/scripts/config --file "$Q3_OUT/.config" \
  -e SERIAL_AMBA_PL011 -e SERIAL_AMBA_PL011_CONSOLE \
  -e USB_DUMMY_HCD -e USB_USBNET -e USB_NET_CDCETHER -e MII -e NET_NS \
  -d USB_DWC3_MSM -d USB_MSM_SSPHY_QMP -d MSM_HSUSB_PHY
tools/q3make 'HOSTCFLAGS=-O2 -Wno-deprecated-declarations' olddefconfig
tools/q3make -j6 'HOSTCFLAGS=-O2 -Wno-deprecated-declarations' Image
python3 quest3/virt-ecm/run.py --out private-diagnostics/virt-ecm-vm
```

O diretório de evidências deve ser novo. O executor confere os hashes das
configurações, do init e do BusyBox, compila o auxiliar estático ARM64 e
limita a coleta serial a 55 segundos. `test-serial.py` verifica o analisador
com dados sintéticos; não substitui a execução da VM.
