# Trim5 — seis CPUs, PSCI e terminal local

## Bloqueio confirmado no BusyBox original

O `init` monta `devpts`. O trim5 habilita `UNIX98_PTYS`, sem `LEGACY_PTYS`.
O BusyBox original e a variante de inspeção de módulos têm
`FEATURE_DEVPTS` desabilitado. Nesse perfil, `networking/telnetd.c` chama
`xgetpty` de `libbb/getpty.c`, que busca PTYs BSD em vez de abrir `/dev/ptmx`.
Ter `/bin/sh`, o applet `telnetd` e o filesystem montado não basta.

Cada linha corresponde a **dois boots** da mesma Image física trim5 em
QEMU virt, com DT da VM. O segundo boot recuperou o console do primeiro
em RAM mantida pelo host, com SHA-256 conferido dos dois lados.

| Evidência privada | PSCI virtual | Resultado | Console anterior |
|---|---|---|---:|
| `trim5-smp-01` | HVC | seis CPUs | 14.262 B |
| `trim5-smp-02` | SMC | seis CPUs | 14.391 B |
| `trim5-smp-pty-01` | SMC | shell via `forkpty` | 14.452 B |
| `trim5-smp-pty-02` | SMC | BusyBox original: `can't find free pty` esperado | 14.478 B |
| `trim5-smp-pty-03` | SMC | BusyBox Unix98: resposta `Linux` | 14.471 B |

Nos dois últimos pares, o mesmo auxiliar de VM verifica `telnetd -i` sobre
um par de sockets Unix locais, com `/bin/uname` como programa fixo. Não há
porta de rede aberta. No controle negativo exige a mensagem de syslog,
nenhum dado e saída 1. Separadamente, o shell local em `forkpty` testa os
três descritores, a versão exata e o código de saída 37. Esse segundo
teste funciona inclusive com o BusyBox antigo: ele não exercita `xgetpty`.
A falha posterior `DT-role` é esperada sem o hardware DWC3 do Quest.

## CPU e cache

`trim5_cpu_topology.py` verifica seis CPUs em dois grupos (2 e 4), seis
L2 distintos apontando para um L3 comum, seis domínios de energia, quatro
estados ociosos distintos e PSCI 1.0 via SMC no DT06 e no modelo. Compara
os nós e referências, não apenas as contagens. O kernel tem `NR_CPUS=6`.
Na VM, PSCI 1.1 foi detectado e cada console registra os cinco secundários
e as máscaras `possible`, `present` e `online` iguais a `0-5`. A opção
`virtualization=on` também altera o ambiente de virtualização: não é uma
comparação que isola apenas a instrução de chamada do firmware.

O L3 comum e as leituras EL0 anteriores não determinam o alcance real da
manutenção de cache, os atributos das páginas ou a última escrita externa.
O contrato de publicação continua pendente; nenhuma nova rotina de cache
foi construída. A presença de PSCI e o boot virtual não atestam desligamento
dos secundários, continuidade do hipervisor ou retenção no aparelho.

## Pacote de revisão Unix98, separado dos testes

`trim5-devpts-layout-01` usa o `init` original e 27 applets, com a opção
`FEATURE_DEVPTS` habilitada e sysroot padrão da toolchain local. O pacote
foi reproduzido byte a byte. Não é o initramfs de 862.536 bytes do teste
PTY, que inclui instrumentação, nem substitui automaticamente o original.

- Arquivo: 578.382 bytes, também o deslocamento exclusivo do fim.
- SHA-256: `8618395a635d07915179fb731902e028eeb6f48cfcacc62732d51d187b757501`.
- 142 páginas, 3.250 bytes de cauda zero, 581.632 bytes arredondados.
- SHA-256 preenchido: `c371b6cdb8c756a16eeb626666346c5c6999225cded3fd958dbf844bb5f961e7`.
- Com as extensões previstas para Image e DT: 6.233 páginas, 25.530.368 bytes.

Em `virt-ecm-devpts-layout-01`, a VM ECM tratou o pacote como **dados**:
18 hashes, quatro execuções, 64 KiB conferidos, avanço mínimo de 4.050.944
bytes por leitor e 18.751 bytes de relatório. Não houve sessão de terminal
via USB. A revisão física anterior de 146 páginas não cobre o novo pacote.

## Próxima evidência física

O trim5 não tem console serial MSM GENI, early console GENI ou netconsole
habilitados. A função USB ACM está compilada, mas não é configurada pelo
init e depende da inicialização do controlador. Não serve como comprovação
de captura anterior ao probe USB. A retenção de pstore no Quest continua
incerta. Antes de qualquer mudança de estado, conferir se os vínculos
de plataforma e os dados de topologia acessíveis no boot atual correspondem
à revisão arquivada. Falta de permissão é informação ausente.
Esse levantamento não habilita transição nem substitui captura independente.
