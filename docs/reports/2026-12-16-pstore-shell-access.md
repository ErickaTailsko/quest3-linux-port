# Quest 3 — acesso ao pstore sem root no boot corrente

Uma consulta somente leitura com UID 2000 confirmou o kernel esperado,
a montagem de pstore e a possibilidade de listar `/sys/fs/pstore`.
Não houve transferência de conteúdo dos logs. A enumeração e as três
respostas remotas tiveram conclusão confirmada e foram auditadas localmente.

Os testes de arquivo regular para `console-ramoops-0` e `pmsg-ramoops-0`
não confirmaram nenhum dos dois. Portanto a abertura para leitura não
foi exercitada. Não concluir que o diretório estava vazio ou que houve
negação de leitura. `/dev/pmsg0` não apareceu como legível; é uma interface
distinta dos registros históricos do pstore.

`panicreporter` apareceu parado na amostra e o estado de `logcatd` ficou
indeterminado. Isso não estabelece a ordem de execução no boot. A
[análise anterior](../../quest3/crashreporter-analysis/RESULTADO.md)
identificou um caminho de remoção de registros, sem demonstrar sua execução.

Nenhum marcador, módulo ou reset. Retenção física continua inconclusiva.
Antes de um teste de retenção, demonstrar leitura de um registro presente
antes dos consumidores ou validar um transporte independente. Uma listagem
tardia não atende a essa condição. Evidências privadas: `trim5-pstore-access-01`.
