# Ensaio real de 31,25 MiB — aquisição recusada, cleanup confirmado

## Resultado

**O intento único autorizado foi executado e cma_alloc retornou NULL.**
O módulo confirmou a identidade do CMA padrão, fez uma chamada externa com
8.000 páginas e align=9, não adquiriu faixa e terminou sem posse/self-pin.
Unload normal, ausência do módulo/endpoint e cleanup remoto foram confirmados.
Não houve retry ou teste em outro tamanho.

| Item | Observação |
|---|---|
| Pedido | 32.768.000 bytes / 31,25 MiB |
| Contagem/alinhamento | 8.000 páginas de 4 KiB / base 2 MiB, ordem 9 |
| Module SHA-256 | `29e5386476b299e884dd7686c9a12f4f13b82c18ad37b0b4f3faed28b7ff07f7` |
| Tamanho do .ko | 290.896 bytes |
| Source SHA-256 | `508a25772762d4cb2b9fd52343474e4b5f5bec52cae56293a27eadb64d25ae54` |
| Identidade default-CMA | true |
| alloc_calls / acquired | 1 / false |
| Tempo observado de alloc | 951.355 ns, aproximadamente 0,951 ms |
| release_calls | 0, pois nenhum handle foi adquirido |
| held / pinned / error | false / false / 0 |
| Inserção / remoção | 1 / 1 |
| Completion | 22 passos conhecidos, retorno zero |
| Módulo/endpoint e arquivos remotos | Ausência/remoção confirmadas |
| Boot | Igual nos checkpoints, sem reset solicitado |

`error=0` é o estado do experimento para NULL tratado, **não sucesso da
aquisição**. O retorno interno de alloc_contig_range não é exportado pelo
relatório. A duração observada não prova deadline nem ausência de impacto.
Não houve leitura independente do PA, bitmap, trace ou dmesg nesta etapa.

## Preparação e proteções

Diretórios separados `.work/cma-imagefit-stock-out-01/` e
`.work/cma-imagefit-module-src-01/`; build terminou com retorno zero, sem
warning/error no log. Os 2.336 arquivos da preparação anterior foram conferidos
como inalterados. Os journals/guards/archives anteriores foram preservados.

29 imports/CRCs correspondem ao symvers stock fornecido. Mantidos CFI, SCS,
Full LTO, MODVERSIONS, PAC/BTI e flags revisadas. A isenção CFI da unidade
de metadata segue a regra Kbuild já revisada, não uma remoção no código do ensaio.
Marcadores, relocations e armazenamento core foram verificados; isto não é
prova exaustiva de CFG, equivalência stock ou demonstração de todos os erros
no hardware.

Inspeção ligada: count=8000/align=9 na chamada alloc, count=8000 no release,
área/página originais em BSS; máscara de base independente do comprimento,
checagem de faixa, caminhos NULL/release-false e retenção após falha de relatório.
Como o comprimento não é potência de dois, não se usa length-1 como máscara.

Runner separado usa instância privada do motor one-shot já testado, com
name/hash/bytes/geometria/prefixo/escopo fixos. O motor pequeno ganhou constantes
para os três literais de perfil; seus valores e comportamento padrão não mudaram.
Hash exato kernel/config/DT permanece exigido; nenhuma normalização de DT.
Os testes fake-ADB exercitam timeout em cada passo, perda de journal/completion,
release-false, recusa de replay e de relatórios de 2/32 MiB.

## Por que NULL não identifica a causa

Na fonte local `mm/cma.c:437–588`, NULL pode corresponder, entre outros casos, a:

- Área não inicializada/inválida ou pedido maior que bitmap disponível.
- Falta de janela livre no bitmap com o alinhamento solicitado.
- Falha no alloc_contig_range por isolamento/migração/outro erro.

A identidade observada e o tamanho nominal checado reduzem algumas hipóteses,
mas não inspecionam campos privados nem provam estado interno do bitmap.
`__GFP_NOWARN` suprime a mensagem normal de falha; não se deve inferir errno
a partir do tempo ou inventar fragmentação como causa confirmada.
`__GFP_NORETRY` bloqueia parte dos retries, não todos os candidatos internos.

### Os 768 KiB de cauda não criam outro candidato alinhado

Sob o modelo desta fonte (pool de 8.192 páginas, base alinhada, order_per_bit=0),
8.000 páginas deixam 192 páginas. O próximo início alinhado estaria na página
512, além dessa folga: há **um único início possível, o início do pool**.

Assim, o pedido de 31,25 MiB evita possuir os 768 KiB finais, mas não pode
deslocar-se 2 MiB para contornar uma página ocupada na janela. A folga não é
garantia de disponibilidade nem de tolerância à concorrência. Uma única página
ocupada no bitmap dentro da janela já bastaria para recusá-la; bitmap livre
ainda não garante migração/isolamento bem-sucedidos. Isto é aritmética/modelo,
não observação da ocupação runtime.

O novo teste sintético cobre essa geometria sem escolher PA ou consultar o
aparelho. Não permite deduzir o maior tamanho viável, nem garante que 30 MiB,
outro tamanho ou outro boot funcionaria.

## Estado e próximo trabalho

O sucesso anterior de 2 MiB continua válido no seu escopo. Não houve aquisição
para o Image neste intento, nem destino retido para Image/initrd/DT. O layout
vigente continua arredondando Image para 32 MiB; o novo módulo não o altera.

Próximo trabalho seguro é offline: estudar redução do Image e requisitos de
destinos/diagnósticos, sem remover proteções ou bases USB/plataforma. Escolher
novo tamanho ou acrescentar telemetria runtime requer novo escopo; a autorização
deste intento está consumida. Não repetir o CLI, apagar guards, desligar drivers,
usar pools dedicados ou trocar o hash para forçar passagem.

Suíte final: **86 grupos aprovados**, zero falhas/ignorados (quatro novos grupos:
C real mock/UBSan, runner fake, verificador negativo e geometria sintética).
O ensaio real não é contado como grupo host.
Cache-leaf B0 permanece PENDING; sem payload, cache, shutdown, reset, flash,
handoff, commit ou push. Progresso global ~40% subjetivo, não prontidão para boot.

Evidências privadas: `private-diagnostics/cma-imagefit-build-01/` e
`private-diagnostics/cma-imagefit-live-01/`. Nenhum comando adicional no aparelho
após o encerramento confirmado.
