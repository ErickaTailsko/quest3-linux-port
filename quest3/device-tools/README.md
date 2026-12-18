# Coleta somente de leitura

## Membros IOMMU — coleta encerrada

`group_members.py` registra tipos padrão e vínculos OF e de grupo em
evidência privada. A autorização de `trim5-group-members-01` foi consumida.
`test-group-members.py` usa transporte simulado e links sintéticos.
Para reanalisar o registro local, executar na raiz do projeto:

```sh
python3 quest3/layout-review/trim5_group_members.py
```

O relatório agregado não estabelece exclusão de DMA ou isolamento de memória.

## Domínios padrão e indicador Gunyah — preparação offline

`domain_snapshot.py` exige autorização específica nova e diário anterior
íntegro. O modo padrão `direct` exige que o shell ADB já tenha UID 0.
O modo explícito `existing-su` usa `su -c` já disponível e autorizado
para executar a mesma consulta fixa. Ambos verificam UID 0 antes de ler
os atributos. A verificação de conclusão ocorre dentro do shell selecionado.
Os modos compartilham uma única autorização por tentativa. Não há detecção
automática, troca de modo em caso de erro ou execução pela linha de comando.

Escopo: tipos padrão de até 64 grupos IOMMU, tipo pelo vínculo do UDC
`dwc3` e indicador de software do driver `gh-watchdog`. Classifica erros
reconhecidos como ausente ou negado; erros não reconhecidos ficam
indisponíveis. Não comprova mapeamentos ativos ou atividade do temporizador.
Um comando, limite local de 25 s, sem repetição. Uma falha congela o
diário; o limite local não cancela uma operação remota.

`python3 quest3/device-tools/test-domain-snapshot.py` usa exclusivamente
arquivos sintéticos e transporte simulado. Os 29 cenários incluem ausência
e recusa do `su`, timeout e rejeição de repetição pelo outro modo.

## Coletor geral anterior

Execute no computador que tem ADB e o Quest autorizado:

```sh
python3 collect-readonly.py --serial SERIAL_DO_QUEST --out quest3-diagnostics
```

Se o aparelho já tiver `su` e as leituras exigirem root, acrescente `--root`. Isso usa o `su` existente apenas nas leituras; não roda `adb root`, não instala ferramentas e não carrega módulos. Sem `--serial`, exige exatamente um dispositivo autorizado. O diretório de saída deve ser novo.

O coletor salva versão/configuração do kernel, DT disponível e propriedades core-hang em hexadecimal, vínculos GPU/USB/watchdog/syncboss, estado software do watchdog, dmesg e listagem de pstore. Alguns arquivos podem ser inacessíveis em determinados firmwares: cada retorno/erro fica no manifest.json e em arquivos .stderr; as outras leituras continuam. Saída 0 indica todas as leituras concluídas; 2 indica coleta parcial ou seleção inválida.

Uma coleta parcial não confirma ausência de recurso no firmware. Configuração com PSTORE não confirma, sozinha, que o conteúdo persistirá após a falha. Este script não captura continuamente logs durante o desligamento nem substitui o transporte EP0 que permanece bloqueado.
