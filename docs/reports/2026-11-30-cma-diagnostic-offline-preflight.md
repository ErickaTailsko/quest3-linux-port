# Diagnóstico instrumentado construído — preflight parou em ADB offline

## Resultado

**O módulo diagnóstico foi implementado, construído e verificado offline,
mas não executou no Quest.** O intento único parou na enumeração local:
uma linha de dispositivo em estado **offline**, nenhum dispositivo selecionado
pronto. Não houve comando root, transferência, inserção, callback registrado,
alocação ou cleanup remoto. Nenhuma nova chamada ADB após a parada.

Consequentemente, **a causa exata dos dois NULL continua desconhecida**.
Os eventos antigos não podem ser recuperados por este módulo.

O pedido do usuário para avançar até obter a causa foi delimitado a um intento
instrumentado de 28 MiB, sem mudanças de flags/tamanho, retry ou payload.
Seu journal e guard estão consumidos e preservados; não retomar ou apagá-los.
Não reiniciar ADB/USB/headset automaticamente para forçar passagem.

## Artefato separado

| Item | Resultado |
|---|---|
| Módulo | q3_cma_diag |
| Bytes | 323.232 |
| SHA-256 | `772149d8d9dde111700b47a596c40b35fa2d35cc1b9bc108db579c513c79c30a` |
| Pedido futuro fixo | 7.168 páginas / 28 MiB, align=9 |
| GFP | GFP_KERNEL / NORETRY / NOWARN, como no intento anterior |
| Imports versionados | 35, CRCs stock conferidos |
| Build | Retorno zero; nenhum warning/error encontrado no log |
| Preparação anterior | 2.336 arquivos conferidos como inalterados |
| Suíte | **94 grupos**, zero falhas/ignorados |

O=/M= separados em `.work/cma-diagnostic-stock-out-01/` e
`.work/cma-diagnostic-module-src-01/`. Mesma revisão kernel/toolchain stock
revisadas; fonte kernel continua com somente o patch host extract-cert.c.
Não houve rebuild ou mudança do Image trim4.

CFI/SCS/Full LTO/MODVERSIONS/PAC/BTI e proteções revisadas mantidos.
O helper de verificação comum ganhou apenas uma política de contagem de calls,
com default anterior intacto; a instância diagnóstica exige duas aquisições/
devoluções de referência distintas (páginas e observer), não só uma.
As regressões dos módulos anteriores continuam aprovadas.

## O que foi implementado/testado

- Enumeração pública dos quatro tracepoints nativos, um objeto por nome;
  ausência/duplicata bloqueia o pedido antes de alloc.
- Callback signatures conferidas pelos helpers tipados do header, antes da
  conversão documentada da API para void *probe. Nenhum __nocfi novo.
- Storage/código core, filtro active/current, recusa de IRQ/nesting/geometria
  divergente/overflow; callback só registra escalares, não aloca ou bloqueia.
- No máximo 64 eventos aceitos; sem copiar/reter PFN/endereço de página.
- Captura começa imediatamente antes da própria chamada e termina ao retornar,
  antes da liberação. Não monitora consumidores alheios deliberadamente.
- Cada callback registrado tem seu status anotado; detach reverso, uma vez,
  seguido de synchronize_srcu e synchronize_rcu antes de soltar o self-pin.
- Falha de detach preserva mask/código/core/self-pin. Falha do relatório com
  callback residual não pode devolver erro de init e liberar código ainda usado.
- Relatório estendido com setup/detach/mask/drain, sequência e contadores;
  parser recusa contradições e bloqueia unload quando restam callbacks.

Os testes executam corpos C reais contra mocks com UBSan: setup parcial em
cada posição, detach recusado em cada posição, filtro de outra task/IRQ,
duplicata start/overflow, retorno NULL, sucesso, release-false e falha de report.
Fake-ADB testa timeout em cada passo e residual callback sem unload/cleanup.
ELF sintético recusa imports, flags, CRCs, calls ou lifecycle inválidos.

Inspeção ligada: cinco callbacks/visitor em .text com marcadores PAC/SCS e
landing pads CFI/BTI, observer em BSS; quatro sites register/unregister unrolled;
alloc 7.168/9; detach falho desvia para retenção; SRCU/RCU antes do module_put.
Não é prova exaustiva de CFG, concorrência ou ABI runtime.
A isenção CFI do iterator kernel já existente continua documentada, não
transformada em alegação de enforcement do callback.

## Limite causal

O parser marca captura completa apenas quando a sequência start/busy*/finish/
info é coerente com a saída direta. Contadores positivos delimitam etapas
encontradas, não identificam necessariamente último errno ou consumidor.
Não publica “bitmap cheio” apenas por observar contadores zero.

Análise adicional possível após captura real: confrontar **em conjunto**
busy events, erros, sequência, saída direta e todos os retornos de ACR na fonte.
Isso pode fechar um ramo de recusa para o novo intento; não reescreve a causa
dos intentos antigos nem presume equivalência integral stock/fonte.
No estado atual não há evento real para aplicar essa análise.

## Bloqueio atual

É necessário restabelecer a conexão/autorizar a depuração USB do Quest até
deixar de aparecer como offline. A ação precisa ocorrer fora deste intento
encerrado. Depois, revisar um novo intento, preservando o guard anterior e
as mesmas checagens exatas; nenhuma autorização ilimitada/retry foi criada.

Evidência privada: `private-diagnostics/cma-diagnostic-build-01/` e
`private-diagnostics/cma-diagnostic-live-01/`. Sem serial/boot UUID/DT bruto
no relatório público local. Sem reset, flash, shutdown, payload, handoff,
commit ou push.
