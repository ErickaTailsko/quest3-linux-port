# Captura DT 04 e preparação offline do intento buddy 02

## Resultado da captura somente leitura

O coletor em blocos concluiu em novo guard próprio: 698.964 bytes em 43 blocos
de até 16 KiB, 47 conclusões conhecidas, hash SHA-256 local igual ao hash remoto
do arquivo inteiro e boot igual nos dois checkpoints. A captura 04 não carregou
módulo, não solicitou memória, não transferiu payload e não efetuou handoff.
As capturas 02/03 permanecem inconclusivas: a captura 04 **não** lhes atribui
conclusão retroativa nem reaproveita seus prefixos.

Comparação offline dos dois DTs completos: 31 bytes brutos diferentes; uma
renomeação de nó RPC acompanhando o valor `reg` de 16 bytes. As propriedades
dos outros 4.365 nós, cabeçalho, reservas, RAM/CMA e mapa de consumidores
coincidem. Ambos os DTs passaram pelo roundtrip binário `dtc`. O identificador
da capability e as localizações privadas estão somente na evidência privada.
Não se infere equivalência em runtime do hypervisor, reservas correntes ou
uma janela livre de 28 MiB.

## Novo intento, ainda sem execução no Quest

`quest3/buddy-imagefit-trial/runner-02.py` usa somente o **hash bruto exato**
da captura 04, sem normalização nem argumento de hash arbitrário. Módulo,
config/release, parser e motor foreground permanecem os mesmos; o runner 01
mantém sua âncora anterior e guard consumido. O novo guard 02 e diretório live 02
**não foram criados** durante os testes offline.

O verificador de proveniência foi executado novamente contra o ELF de 394.016
bytes, a config stock, `Module.symvers` stock e as cópias das fontes. O resultado
é igual a `build-verification.json`: 20 imports com versões coincidentes e flags
CFI, SCS, Full LTO, MODVERSIONS, PAC/BTI preservadas. Os testes de fake ADB
incluem recusa do hash anterior, congelamento em cada falha/timeout, ausência
de retry e liberação apenas de handles próprios. **103 grupos host passaram;
zero falhas/ignorados.** Isso não prova funcionamento em hardware.

O próximo passo de dispositivo seria uma **nova carga de módulo e transação de
memória**, não mera verificação rotineira. Por isso exige consentimento específico
para o intento 02: até sete pedidos de 4 MiB, no máximo uma inserção, liberação
imediata dos próprios blocos; unload normal e cleanup somente após conclusão
conhecida sem residual. Sem escalada, retry, flash, reset, shutdown, payload,
staging ou handoff. Qualquer conclusão desconhecida congela comandos posteriores,
inclusive reads/cleanup; timeout não cancela trabalho remoto.

Mesmo se os sete blocos forem contíguos, são devolvidos no próprio ensaio.
Ainda faltam destinos **retidos** para Image/initrd/DT, publicação de cache,
lifetime, quiescência DMA/SMMU/firmware/watchdog, entrada ARM64 e logs.
BusyBox **não iniciou** no Quest. Nenhum commit ou push.

Evidência detalhada privada:
`private-diagnostics/buddy-imagefit-dtb-capture-04/`. Hash e política no
`quest3/buddy-imagefit-trial/dtb-anchor-review-02.json`.
