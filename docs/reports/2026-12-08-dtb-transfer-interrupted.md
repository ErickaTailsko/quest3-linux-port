# Capturas DT interrompidas; coletor em blocos preparado offline

## Resultado

O usuário explicou que o Quest reiniciou por falta de bateria e reiterou a
continuidade das verificações já autorizadas, reservando nova consulta a
alterações críticas/com risco. Isso orienta o processo; não foi tratado como
permissão para ignorar resultado incerto ou fazer handoff não revisado.

A captura 02, somente leitura e limitada a 1 MiB, parou no transporte.
Depois disso o usuário pediu explicitamente reiniciar o procedimento, pois o
Quest estava novamente visível no ADB. Foi criado um **novo** intento 03 e
guard, preservando o 02 como inconclusivo, sem retomar ou apagar seus registros.
O novo intento também parou no transporte. Não houve tentativa automática
adicional depois de cada parada.

| Observação | Captura 02 | Captura 03 |
|---|---|---|
| Enumeração / boot-before | Concluídos | Concluídos |
| Completions conhecidos | 2 | 2 |
| Comando sem conclusão válida | Leitura do FDT | Leitura do FDT |
| Bytes stdout preservados | 81.920 | 389.120 |
| Totalsize no header parcial | 698.964 | 698.964 |
| Frame de conclusão presente | Não | Não |
| Status local de transporte | Não registrado numericamente | **255** |
| Boot-after solicitado | Não | Não |
| Módulo / ensaio allocator / payload | Nenhum | Nenhum |

Na captura 02 o guard indica erro de transporte; o valor numérico exato não foi
preservado. A captura 03 foi instrumentada para salvar status, comprimentos e
hashes brutos antes do parsing, e registrou 255/389.120 bytes/stderr vazio.
Não inventar o status da captura 02.

O prefixo menor coincide com o começo do maior, mas ambos são prefixos
incompletos. Não podem ser juntados para produzir o fim ausente. Não há DT
completo novo validado, mudança de âncora ou avaliação da diferença RPC/RAM/CMA.
Não afirmar desconexão física, sleep, falha do cabo, timeout ou causa kernel:
a causa do transporte não foi medida.

ADB visível é insuficiente para demonstrar uma transferência completa.
255 não é frame do comando remoto e não prova quando/como head/shell terminou.
Nenhuma leitura, limpeza ou carga foi enviada após a parada do intento 03.
Não há módulo novo pendente de unload: esses intentos sequer pediram inserção.

## Trabalho offline para reduzir a dependência de uma transferência longa

Implementado `quest3/dtb-chunk-capture/collector.py`, ainda **não executado no
Quest**. Transfere até 16 KiB por requisição, codificados em base64, com limite
total abaixo de 1 MiB e no máximo 64 requisições. Para o tamanho indicado nos
headers parciais seriam 43 blocos, não uma promessa de tamanho atual aprovado.

A revisão encontrou um detalhe importante em `fs/kernfs/file.c:184–187`:
binários sysfs são lidos no máximo uma página por read. Por isso o coletor usa
quatro registros de 4 KiB, não dd bs=16KiB count=1. Evita depender de uma opção
iflag não confirmada na ferramenta Android. Utilitários no alvo ainda não foram
testados por esse novo caminho.

Cada retorno tem frame/token verificados, base64 canônico e tamanho exato.
Validação local do FDT completo, hash SHA-256 de todo o arquivo e checkpoints
de boot devem concordar antes de gravar live.dtb. Hash de admissão de módulo
permanece independente/exato e não é alterado pelo coletor.

dd stderr é descartado; o sucesso da pipeline base64 **não** é tomado como
sucesso de dd. Tamanho exato e igualdade do hash do arquivo completo impedem
admissão de chunks curtos, prefixos ou dados corrompidos. Não há retry nem
reaproveitamento/concatenação com tentativas anteriores.

Testes fake cobrem dois chunks, cortes, 255, frame ausente, guard remoto,
hash/boot divergente, replay de guard, perda de captura durável e timeout em
todos os passos. **102 grupos host aprovados**, zero falhas/ignorados.
Um grupo novo de transporte, não um teste real de alocação.

## Bloqueio operacional atual

Não falta autorização para as verificações rotineiras já combinadas; falta
uma captura íntegra e conclusão inequívoca do procedimento. Os intentos 02/03
permanecem congelados/inconclusivos. O coletor novo não desfaz essa condição
nem dispara outra execução automaticamente.

A próxima retomada deve ter escopo próprio de recuperação/reinício, sem
declarar retroativamente que o comando anterior terminou. Não efetuar reset
ou encerrar processos por conta própria. Se um novo boot for confirmado
externamente, isso deve ser registrado como fato novo, não inferido do ADB.

O módulo buddy, seu SHA, fontes/proteções, runner e âncora DT permanecem iguais.
O ensaio allocator continua não executado e BusyBox não iniciou no novo kernel.
Evidências privadas: `private-diagnostics/buddy-imagefit-dtb-capture-02/` e
`private-diagnostics/buddy-imagefit-dtb-capture-03/`. Sem commit/push.
