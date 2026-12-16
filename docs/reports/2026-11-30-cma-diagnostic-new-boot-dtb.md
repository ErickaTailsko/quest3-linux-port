# Diagnóstico intento 04 — root confirmado, novo boot e DT divergente

**A nova tentativa expressamente solicitada passou pela confirmação root.**
Kernel release e hash config correspondem ao perfil revisado. Parou no hash
bruto do FDT, antes de criar diretório, transferir ou inserir o módulo.

| Item | Observação |
|---|---|
| Passos concluídos | 6, completion conhecido e retorno zero |
| Root | Confirmado por id |
| Kernel/config | Correspondentes |
| Boot | Diferente dos ensaios CMA concluídos anteriormente |
| FDT esperado | `94146e12b63c956f21c66601eac354044702d0d520e25d93f693e6088ea64741` |
| FDT observado | `6585b88443fb974d60956d5db9801bd47b203e2bb77f1ed23afb4dc563d5515a` |
| Diretório/transferência/inserção | Nenhum solicitado |
| Callback/alocação pelo fluxo | Nenhum solicitado |
| Comandos após parada | Nenhum |

Os intentos 01/02/03 e seus guards não foram retomados. O novo intento 04 está
encerrado, com journal/guard preservados. Os timeouts de id anteriores não foram
reclassificados retrospectivamente como conclusões conhecidas.

Busca **somente local** conferiu 21 DTBs em private-diagnostics e quest3, sem
encontrar o novo hash. A alteração anterior de capabilities Gunyah não permite
presumir o conteúdo do novo DT. Não foi alterado o hash do runner, ignorado
campo ou usado DT normalizado.

Próximo dado necessário: uma **nova captura read-only limitada a 1 MiB do FDT**,
com checkpoints de boot antes/depois, armazenamento privado e comparação com
a captura revisada. A captura exige escopo próprio; não foi executada como
cleanup/retry do intento encerrado. Nenhuma carga fica autorizada por capturar.

A causa dos NULL anteriores segue desconhecida. O observador está construído,
mas não foi carregado nesta etapa. Mesmo uma futura captura nesse boot novo não
provará retrospectivamente a causa das recusas no boot antigo.

Evidências: `private-diagnostics/cma-diagnostic-runner-review-04/` e
`private-diagnostics/cma-diagnostic-live-04/`.
94 grupos anteriores mantidos, nenhum teste/grupo novo. Sem mudança de módulo,
proteção, driver, loader, reset, flash, payload, handoff, commit ou push.
