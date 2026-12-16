# Runner do ensaio CMA — implementado; preflight sem aparelho conectado

## Resultado e bloqueio atual

**Nenhuma carga ou alocação foi tentada.** O intento autorizado parou na
enumeração ADB: processo retornou zero e stdout continha somente
`List of devices attached`, sem aparelhos.

O registro local confirma:

- Último/único passo: `enumerate`, completion conhecido, lista vazia.
- Nenhum comando `su`, consulta root, transferência, mkdir remoto ou insmod.
- `insertion_attempts=0`, `removal_attempts=0`, `directory_created=false`.
- Nenhuma chamada real de allocator/release e nenhum resultado de RAM adquirido.
- Nenhum retry, espera/poll, reconexão automática, reset ou cleanup posterior.

Não confundir esse bloqueio conhecido com timeout de um módulo em execução:
não há operação kernel iniciada por este runner para reconciliar.
A autorização/intento local consumido e o output **permanecem preservados**;
não foram apagados ou alterados para permitir replay.

## Implementação entregue

`quest3/cma-small-allocation/runner.py` é separado do controlador de identidade
anterior, que continua `EXPECTED_MODULE = None`. Ele só aceita o hash exato do
[artefato ARM64 revisado](2026-11-27-cma-small-allocation-arm64-build.md):
`6f14aed728153e3a6f91c4799ad5b0bee3886e8531a47d55a4c016dfc01075b4`.

O fluxo implementado, ainda não exercitado além da enumeração real, inclui:

1. Consentimento explícito, arquivo de consumo exclusivo e journal durável.
2. Exatamente o dispositivo selecionado; existing su root, boot ID, release e
   hashes config/DT. Só hashes, não nova extração genérica desses arquivos.
3. Ausência prévia de módulo/endpoint; diretório remoto novo root-owned 0700,
   com identidade de inode/device conferida antes de ações que o usam.
4. Transferência binária única por stdin, criação sem clobber e conferência de
   comprimento/hash. Sem upload de script, chunks com retry ou adb root.
5. Intenção durável antes da única inserção com token e pedido fixo de 2 MiB.
6. Parser estrito do relatório imutável, com coerência entre aquisição, release,
   erro, held/pinned e tempos; flags de cache/boot obrigatoriamente falsas.
7. Apenas sem posse residual: remoção condicionada ao mesmo boot, relatório/
   token/hash e refcount zero; ausência posterior; remoção do arquivo próprio
   por hash/identidade e rmdir do diretório, sem rm recursivo.

Para comandos remotos, frame de completion vem do shell foreground que
aguardou o comando. Enumeração ADB é registrada separadamente como processo
local, não apresentada como recibo de completion de código no aparelho.
Frame/nonce não autenticam hardware nem impedem ação concorrente de root;
o protocolo pressupõe uso serializado e ambiente operador confiável.

Não há cleanup em finally: qualquer erro congela toda emissão posterior.
Perda de completion/durabilidade nunca dispara reads, unload ou release para
“descobrir o que ocorreu”. A liberação da operação já iniciada pode continuar
no kernel; isso não permite enviar outro comando. Timeout de observação
(15 s por passo, 60 s para inserção) só encerra o cliente local ADB, não prova
cancelamento ou prazo duro da operação remota.

## Evidência e testes

- `private-diagnostics/cma-small-runner-review-01/`: snapshots/revisão/testes e
  rechecagem do ELF feitos **antes** do acesso ADB.
- `private-diagnostics/cma-small-live-01/`: journal e stdout/stderr reais da
  enumeração que recusou iniciar o ensaio.
- `private-diagnostics/cma-small-live-authorization-01.json`: registro de
  consumo do primeiro intento, mantido sem reset.

Novo `test-runner.py` testa exclusivamente transporte fake: sucesso e resultados
negativos, parser, identidade/âncoras divergentes, transferência e hash, release
false, frames ausentes/estranhos/duplicados, timeout depois de cada passo,
erro de transporte, falha de journal/captura após inserção e replay recusado.
Também verifica quoting/binário/timeout do adapter sem lançar subprocesso ADB.

Suíte completa: **82 grupos aprovados, zero falhas/ignorados**. Nenhum desses
grupos é teste real de aquisição no Quest. O .ko não mudou nem foi reconstruído.

## Retomada necessária

O operador precisa conectar o Quest por cabo USB de dados, habilitar depuração
e aceitar a autorização RSA deste computador no aparelho desbloqueado.
Depois da confirmação de conexão, revisar novo intento/escopo de preflight
sem reaproveitar ou remover os registros anteriores. Não mudar endereços,
diminuir guards, trocar o binário ou repetir insmod para contornar falha.

A aprovação de um ensaio 2 MiB não autoriza 32 MiB, buddy, payload, cache leaf,
shutdown, watchdog/QMP, flash ou handoff. B0 do leaf continua PENDING e o porte
não tem novo boot demonstrado. Progresso ~40% subjetivo, sem aumento pela
enumeração. Sem commit/push.
