# Ensaio CMA trim5 — concessão e devolução confirmadas

O intento 01 posteriormente autorizado concluiu `pair-observed` no Quest.
Guard consumido, nenhuma página retida. [Resultado no aparelho](../../docs/reports/2026-12-16-trim5fit-result.md).

O módulo `q3_cma_trim5fit.ko` mede a capacidade para a Image trim5 de
23,125 MiB, arredondada para **24 MiB**. Uma chamada externa a `cma_alloc`
com 6.144 páginas e alinhamento de ordem 9, somente após confirmar o CMA
padrão de 32 MiB. O kernel pode migrar páginas, fazer reclaim e repetir
operações internas. Não há garantia de duração ou de concessão.

O código deriva do trim4fit mudando somente identidade e geometria. A
liberação imediata usa a área, o handle e a contagem originais, inclusive
se a geometria retornada for recusada. NULL não chama release. Falha de
release conserva estado e referência do módulo. Não há acesso a payload.

Build separado `.work/cma-trim5fit-stock-out-01` e
`.work/cma-trim5fit-module-src-01`. `build-verification.json` registra o
ELF ARM64, os 29 imports, as versões e as flags. Na desmontagem do init,
as chamadas de alocação e liberação usam 6.144 páginas; alinhamento 9
na alocação. Esses controles não provam a execução em hardware.

O runner exige o módulo exato, release, config e SHA bruto da captura 05.
Uma inserção; sem retry ou escalada. Remoção normal somente com report
válido sem posse residual, hash do report e refcount conferidos. Qualquer
conclusão desconhecida interrompe todos os comandos, até leituras ou
limpeza. Timeout não cancela a execução remota.

109 grupos host aprovados, inclusive os corpos C sob UBSan, cinco posições
sintéticas, limites, negativos ELF e transporte simulado. O guard real não
foi consumido na preparação. A carga requer autorização específica. Mesmo
sucesso devolve a faixa, não retém destino nem inicia o kernel.

Evidências: `private-diagnostics/cma-trim5fit-build-01/`.
