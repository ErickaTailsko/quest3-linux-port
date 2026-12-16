# Ensaio de 28 MiB — NULL, sem posse residual, cleanup confirmado

**Intento único concluído.** O módulo confirmou a identidade do CMA padrão,
fez uma chamada externa de 7.168 páginas, align=9, e cma_alloc retornou NULL.
Não houve faixa adquirida nem chamada release; unload normal e remoção dos
arquivos/diretório remotos foram confirmados.

| Item | Resultado |
|---|---|
| Pedido | 29.360.128 bytes / 28 MiB |
| Páginas/alinhamento | 7.168 × 4 KiB / base 2 MiB |
| Módulo | q3_cma_trim4fit, 290.896 bytes |
| Module SHA-256 | `1733ecd93dc4e27e211f83569a6729585e5a266c6ea1c181904d32d69a37d22f` |
| Source SHA-256 | `ed89892a83c49849807d988e153463cfd9fa3d07d8432baf15f6ce6043e95dbe` |
| Identidade CMA | true |
| alloc_calls / acquired | 1 / false |
| Duração observada da chamada alloc | **300.885 ns / aproximadamente 0,301 ms** |
| release_calls | 0 |
| held / pinned / error | false / false / 0 |
| Inserção/remoção | 1 / 1 |
| Completion | 22 passos conhecidos, retorno zero |
| Boot | Igual nos checkpoints; sem reset solicitado |
| Ausência módulo/endpoint e cleanup remoto | Confirmados |

error=0 é o tratamento esperado de NULL pelo experimento, não aquisição bem
sucedida. O tempo não prova deadline, ausência de impacto ou errno interno.
Não se mediu PA, bitmap ou motivo de falha ACR.

## Escopo autorizado e preparação

Após a redução offline do Image, o usuário respondeu “continue” ao pedido
explícito de preparar e executar **um** ensaio de 28 MiB, sem retry/payload/salto.
A mensagem repetida de continuidade não foi interpretada como duas tentativas.

Artefato, código e O=/M= separados. Build terminou com retorno zero, nenhum
warning/error encontrado no log. Os 2.336 arquivos da preparação anterior
foram conferidos como inalterados. Mesma revisão/toolchain/proteções revisadas
dos ensaios anteriores: CFI, SCS, Full LTO, MODVERSIONS, PAC/BTI.
29 imports/CRCs stock conferidos. Não houve rebuild do target trim4.

Inspeção ligada confere count=7168, align=9 e GFP 0x12cc0 no alloc; count=7168
e handles originais no release; máscara de alinhamento separada do comprimento,
limite superior de PA-base 4 MiB, estado em BSS e caminhos de NULL/release-false/
falha de relatório. Não é prova exaustiva de CFG ou de todos os erros no hardware.

Runner em instância privada do motor one-shot já revisado, com nome/hash/
geometria/prefixo/escopo fixos e hashes exatos config/DT. Sem argumento de tamanho,
relaxamento do DT, retry, resume ou nova consulta após encerramento.

Três novos grupos host: corpos C efetivos mock/UBSan, runner fake-ADB/freeze,
verificador ELF negativo. Cobrem três posições relativas sintéticas válidas
(0/2/4 MiB), limite superior, relatório 2/31,25/32 MiB recusado, perda de
completion/journal e residual self-pin. Suíte: **90 grupos**, zero falhas/skips.

## Consequência

Os resultados observados são agora:

- 2 MiB: aquisição/liberação confirmadas no intento anterior.
- 31,25 MiB: NULL, sem aquisição.
- **28 MiB: NULL, sem aquisição.**

Isso não demonstra monotonicidade da capacidade entre momentos, que 2 MiB seja
o máximo, ou que outro tamanho funcionará. A otimização trim4 continua válida
como redução medida, mas **não resolve por si a aquisição no stock**.
Nenhum destino ficou retido para Image/initrd/DT.

## Revisão local da telemetria — sem consultar o aparelho

Antes de propor mais sondagens, conferido o config stock já capturado:

- `CONFIG_CMA_SYSFS` não habilitado.
- `CONFIG_DEBUG_FS` não habilitado.
- `CONFIG_CMA_DEBUG` não habilitado.
- Tracepoints compilados não provam que exista um consumidor/endpoint ativo.

`mm/cma_sysfs.c` só oferece contadores cumulativos de páginas pedidas com
sucesso/falha, não ocupação ou maior janela; ainda há gate experimental no init.
Esse config não permite assumir que tal interface esteja disponível.
`mm/cma_debug.c` tem used/maxchunk/bitmap, mas depende de debugfs; também contém
endpoints de escrita alloc/free que não devem ser usados. Não foi tentado montar
debugfs ou alterar o stock para obter esses dados.

A mensagem normal de falha em mm/cma.c está condicionada a !__GFP_NOWARN; nosso
pedido usa NOWARN. Portanto nem uma nova leitura genérica de logs garante
recuperar a causa. Não foi solicitada aqui uma coleta sem perspectiva definida.

Um diagnóstico futuro precisará de um plano próprio: evidência pré-existente
útil, ou telemetria estritamente revisada com APIs/ABI/contexto seguros. Não ler
struct cma privada, procurar símbolos/probes ou desabilitar proteção para
acessar bitmap. Não desligar consumidores/drivers nem emprestar pools dedicados.
Nova alocação, callback/trace ou leitura no aparelho não está autorizada por
este intento consumido.

## Estado final

Nenhum comando adicional no Quest após os 22 passos concluídos. Sem payload,
cache, shutdown, reset, flash, handoff, commit ou push. Controlador antigo
continua desarmado; B0 do leaf e demais gates independentes permanecem pendentes.

Evidência privada: `private-diagnostics/cma-trim4fit-build-01/` e
`private-diagnostics/cma-trim4fit-live-01/`. Relatório e resumo públicos locais
não contêm serial, boot UUID, capabilities ou DT bruto.
