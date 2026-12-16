# Trim5: reduzir o pedido sem alterar as proteções

## Resultado medido

Build separado concluído: `5.10.246-gd7102a837402-q3-usb-trim5`.
Image em disco: 22.643.200 bytes. Tamanho efetivo no cabeçalho ARM64:
**23,125 MiB**, contra 26,75 MiB do trim4. Pedido arredondado: **24 MiB
(6.144 páginas)** em vez de 28 MiB. O verificador passou nos nove comandos
e na comparação byte a byte da config esperada. SHA e flags estão em
`quest3/usb-trim/trim5-verification.json`; `boot_tested=false` nesse arquivo
refere-se à verificação estática anterior aos testes abaixo.

`python3 quest3/usb-trim/qemu-smoke.py --trim5 --out DIRETORIO_NOVO`
chegou ao BusyBox com initramfs original; outra VM com `--diagnostic-init`
confirmou a recusa `DT-role` esperada pela ausência do DWC3 no DT virtual.
Consoles recuperados: 13.051 e 13.091 bytes. Não houve teste de ECM ou
operação no Quest. Evidência: `private-diagnostics/usb-trim5-build-01/`
e `private-diagnostics/trim5-host-01/`.

`kernel/kheaders.c:19–27` inclui o arquivo de headers comprimido em `.rodata`.
O arquivo `kernel/kheaders_data.tar.xz` aparece exatamente uma vez na Image
trim4, com 3.758.176 bytes (3,584 MiB). Não é DWARF externo nem espaço
recuperável por simples compressão do initramfs.

O candidato desativa apenas `CONFIG_IKHEADERS`, mantendo `CONFIG_IKCONFIG`
e os demais valores da config trim4. Perde-se `/sys/kernel/kheaders.tar.xz`
no kernel alternativo, usado para compilar ferramentas de tracing no alvo.
O init BusyBox não usa essa interface. A saída incremental separada parte
de uma cópia do trim4; a Image e o vmlinux herdados foram separados dos novos.

O verificador `tools/verify-usb-trim5.py` exige config exata, release próprio,
ausência do símbolo do arquivo, teto ARM64 de 24 MiB e os mesmos controles
de compilação de nove unidades do trim4. A suíte host de 106 grupos passou
com testes sintéticos na fronteira de tamanho e rejeição de artefatos alterados.
O relatório de verificação do build é independente dos testes sintéticos.

## Efeito sobre o bloqueio

No modelo de CMA padrão **vazio** de 32 MiB com base alinhada e passos de
2 MiB, o número de posições para um pedido de 28 MiB é três. Para 24 MiB
é cinco. A interseção de todas as posições de cada pedido mede, respectivamente,
24 e 16 MiB. Uma reserva no trecho comum ainda pode bloquear todas as opções.
Não há leitura do bitmap atual, probabilidade estimada ou concessão de RAM.

Nem o resultado negativo de 28 MiB nem o conjunto buddy não adjacente
determinam se um novo pedido de 24 MiB funcionaria. Os runners originais e
guards consumidos não servem para um pedido diferente. Somente uma concessão
real e retida comprovaria um destino, ainda distinto de uma transição segura.
