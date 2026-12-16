# DT atual comparado e conjunto BusyBox revalidado — ainda sem boot no Quest

## Resultado de hardware: captura, não boot

A captura privada autorizada terminou no mesmo boot da confirmação de perfil
01 e dos vínculos 02, com checkpoints próprios iguais.

- DT completo: **698.964 bytes**, abaixo do limite de 1 MiB; header totalsize
  coincide exatamente com a quantidade capturada.
- SHA-256: `521dfc227194c204caa2838349f92d653c064bce9aeea7c8e509aec3064d87d8`,
  igual ao hash limitado observado na confirmação anterior. Esta captura
  resolve a ressalva anterior de tamanho/hash potencialmente truncado.
- Quatro completions conhecidos, três comandos root, todos retorno zero.
- Nenhum comando depois de boot-after; nenhuma escrita no aparelho, módulo,
  alocação, buffer liberado, reset ou desligamento de driver solicitado.

## Comparação exata local com a âncora revisada

Comparado a `6585b88443fb974d60956d5db9801bd47b203e2bb77f1ed23afb4dc563d5515a`:

| Evidência | Resultado |
|---|---|
| Nós antes/depois | 4.366 em cada |
| Mudança de nome | Um nó resource-manager-rpc, mesmo pai |
| Única propriedade diferente desse nó | reg de 16 bytes |
| Interpretação pela fonte anteriormente revisada | Dois capids u64 TX/RX, não faixas RAM |
| Unit-address | Igual ao primeiro capid em ambos |
| Outros nós/propriedades | 4.365 integralmente idênticos |
| RAM, reserved-memory, linux,cma e vínculos | Idênticos |
| Header, memreserve e boot CPU | Idênticos |
| Bytes brutos diferentes | 31 |
| Blob após mascarar apenas os dois spans exatos para comparação offline | Idêntico |

Esse mascaramento é **somente demonstração local da diferença**, não política
de admissão runtime. Raw/decoded DT, offsets e capids permanecem privados.
`dtc` aceitou os dois blobs; roundtrip do DT atual preservou a semântica segundo
o leitor independente local. A extração do mapa de consumidores é idêntica.

Release e config haviam coincidido no mesmo boot. Isso permite relacionar
os vínculos observados à mesma topologia DT revisada, sem provar equivalência
completa do binário stock, lifetime contínuo, bitmap ou reservas físicas.
O pool atômico Qualcomm de 256 KiB continua conclusão **dependente da fonte e
do sucesso do probe**, não tamanho/endereço medido diretamente no aparelho.
Minidump bound não comprova sucesso dos buffers opcionais pedidos no init.

Nenhum runner ou módulo foi reancorado. Seu hash exato anterior permanece;
não é permitido carregá-los neste DT divergente contornando a verificação.

## Progresso concreto para o objetivo BusyBox

Após o usuário pedir continuidade até BusyBox no Quest:

1. Gerado **novo DT de destino USB2 privado**, somente no computador, a partir
   da captura atual. Exatamente as sete mudanças já revisadas: papel periférico,
   high-speed, UCSI e conexões de role-switch; RAM/reservas e PHYs preservados.
2. Executados negativos e idempotência do patcher com esse novo DT de entrada.
3. Revalidado o initramfs existente em cópia privada: CPIO, console, BusyBox
   estático ELF ARM64, applets necessários, sintaxe do init e aritmética do shell
   em QEMU user emulation. Originais e candidatos antigos não sobrescritos.
4. Suíte host reexecutada: **96 grupos aprovados, zero falhas/ignorados**.

Isso **não** executou o init no Quest, inicializou USB em hardware, testou o
kernel em QEMU ou demonstrou shell BusyBox no aparelho. Não executar o init
de destino dentro do Android stock: ele altera mounts e configura gadget USB.

## Bloqueio real antes de poder iniciar o novo kernel

O Image trim4 protegido requer destino de 28 MiB sob a política atual. O último
ensaio instrumentado não obteve janela no bitmap antes de ACR; nenhum destino
Image/initrd/DT está retido. A nova captura não muda esse resultado, nem demonstra
disponibilidade atual.

Conhecer consumidores e preparar payload não permite escrever em um endereço
aparentemente livre. A concessão deve vir do allocator com handle e par de
liberação. Não repetir tamanhos, liberar pools de outros drivers ou desabilitar
proteções para forçar espaço.

Mesmo resolvendo RAM, staging por endereço retornado, publicação de cache,
lifetime e transição de contexto, quiescência DMA/SMMU/watchdog/firmware,
entrada ARM64 e logs recuperáveis continuam pendentes. Não saltar diretamente
do sucesso desses testes host para um handoff real.

A instrução de continuar até BusyBox orienta o objetivo; não transforma os
gates acima em aprovados. O próximo trabalho de memória precisa de um desenho
revisado que obtenha nova evidência útil ou concessão segura, não de replay do
ensaio anterior ou bypass da âncora DT. Não existe neste estágio um comando de
boot revisado que possa ser executado com segurança.

Evidência e novo DT de destino:
`private-diagnostics/cma-consumer-dtb-capture-01/`. Sem publicação do DT,
commit/push ou alteração de kernel, Image, proteções ou módulo diagnóstico.
