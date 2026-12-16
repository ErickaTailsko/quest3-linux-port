# Vínculos de consumidores — coleta interrompida antes dos vínculos

## Resultado

A coleta read-only autorizada passou pela enumeração ADB e leu o boot ID.
Esse boot difere daquele do intento diagnóstico 05. O coletor impôs um guard
de correlação com o boot do diagnóstico e **parou antes de ler os drivers**.

| Item | Resultado |
|---|---|
| Enumeração | Concluída, dispositivo selecionado pronto |
| Comando root | Somente leitura do boot ID, conclusão conhecida |
| Boot atual = diagnóstico 05 | Não |
| Leitura de vínculos | Não solicitada |
| Checkpoint boot-after | Não solicitado após a parada |
| Módulo / alocação / escrita | Nenhum solicitado |
| Comandos após a parada | Nenhum |

Não há nova evidência de quais drivers estão vinculados no aparelho.
O mapa anterior continua sendo fonte/DT capturado, não titular runtime.
Nada indica quando ou por que o boot mudou; não se afirma reinício durante
esta coleta.

## Correlação versus observação atual

O guard adicional conservador evitou confundir reservas de outro boot com
as do ensaio. Não é necessário exigir o boot antigo para observar bindings
**atuais**, desde que isso seja declarado como escopo diferente.

Uma nova coleta pode limitar-se ao boot atual com checkpoints antes/depois
iguais, saída total até 16 KiB, mesmos dois diretórios de driver e nenhuma
escrita, módulo ou alocação. Esses resultados não explicariam retrospectivamente
quem ocupava o CMA no intento 05. Um vínculo atual tampouco comprova posições
ou tamanhos de reservas atuais.

O intento de coleta 01 está encerrado, com journal e guard preservados.
Não retomar, apagar guard ou emitir automaticamente novos comandos para
contornar a parada. É necessário confirmar o novo escopo de observação atual.
Nenhuma checagem de hash de módulo/DT foi relaxada ou alterada.

Evidência privada: `private-diagnostics/cma-consumer-bindings-01/`.
96 grupos anteriores mantidos; nenhum código/teste novo nesta captura.
Sem reset, desligamento, buffers liberados, payload, handoff, commit ou push.
