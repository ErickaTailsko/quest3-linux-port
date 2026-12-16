# Diagnóstico real — pedido de 28 MiB recusado na busca do bitmap

## Conclusão e escopo

**O intento instrumentado 05 capturou uma recusa compatível exclusivamente com
ausência de uma janela livre no bitmap para 7.168 páginas e align=9, segundo
os caminhos da fonte kernel revisada.** A recusa ocorre antes de ACR, isolamento
ou migração de páginas. Não é uma medição do bitmap bruto nem do seu titular.

Essa é a **causa imediata deste novo intento**, inferida da sequência real
completa mais a revisão dos retornos do allocator. A equivalência integral
entre binário stock e fonte não foi demonstrada, portanto a dependência da
fonte está explícita. Não se provou retrospectivamente a causa dos dois NULL
anteriores: eles ocorreram em outro boot e não tinham essa telemetria.

Não significa “toda a RAM acabou”, “só existem 2 MiB utilizáveis”, nem que
o CMA inteiro esteja ocupado. A distribuição das reservas no bitmap pode
impedir a janela grande mesmo havendo páginas livres em outras posições.
Não foi identificado qual consumidor detém as reservas.

## Observação real

| Campo | Observado no relatório do módulo |
|---|---|
| Pedido | 29.360.128 bytes, 7.168 páginas de 4 KiB, align=9 |
| Identidade default-CMA | true |
| Chamadas alloc | 1 |
| Retorno | NULL, acquired=false |
| Duração alloc | 58.072 ns, aproximadamente 0,058 ms |
| Release | 0 chamadas, pois nada foi adquirido |
| Eventos aceitos | **3: start → finish → info** |
| Estado da sequência | phase=3, bad=0 |
| busy_retry | **0** |
| migrated / reclaimed / mapped | **0 / 0 / 0** |
| isolate_fail / migrate_fail / test_fail | **0 / 0 / 0** |
| setup_error / detach_error | **0 / 0** |
| mask / trace_pinned | **0 / 0** |
| drained | **1** |
| held / pinned de páginas | **false / false** |
| Inserção / remoção | **1 / 1** |
| Absência módulo/endpoint e cleanup remoto | Confirmados |
| Completions | **22 conhecidos**, retorno zero |

A captura foi limitada à task da própria chamada. Não houve overflow,
contradição trace/retorno ou callback residual reportado. Não foi publicado
PFN, pointer ou conteúdo de páginas. Não houve payload, cache ou handoff.
O tempo curto não é usado como prova causal ou garantia de deadline.

## Por que não é apenas “contadores zerados”

O classificador genérico permanece conservador:
`null-zero-failure-counters` / `null-unresolved`. Ele não recebe a prova de
todos os retornos internos nem atesta equivalência runtime da fonte.

A conclusão específica usa **em conjunto**:

1. Houve start, finish e info válidos para a chamada própria, e NULL direto.
2. Nenhum busy_retry foi aceito; todos os contadores de estágio são zero.
3. Observer completo e sem bad; quatro registros tiveram sucesso, callbacks
   removidos e SRCU/RCU drenados antes do relatório final.
4. Revisão de **todos os retornos** dos dois helpers na fonte local.

### Eliminação dos outros caminhos na fonte

Revisão `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`:

| Caminho | Evidência que produziria / por que não corresponde |
|---|---|
| Área/count/bitmap inválidos antes de start (`mm/cma.c:454–461`) | Não produz a sequência completa observada |
| Pedido maior que bitmap interno (`470–471`) | start, mas sem finish/info |
| ACR bem-sucedido (`529–531`) | Retorna uma página, não NULL |
| Isolamento inicial falha (`page_alloc.c:8904–8909`) | Sempre marca ACR_ERR_ISOLATE |
| Migração retorna erro (`8764–8835`, `8927–8929`) | Retornos negativos marcam ACR_ERR_MIGRATE; os demais saem como zero no helper |
| Teste de isolamento falha (`8973–8978`) | Marca ACR_ERR_TEST e retorna EBUSY |
| isolate_freepages_range falha (`8982–8985`) | EBUSY, mesmo sem contador de estágio |
| Qualquer ACR com EBUSY (`cma.c:541–542`) | Emite busy_retry |
| ACR com outro erro | Nesta fonte, é alcançado pelos caminhos com marcação de isolamento/migração acima |

As marcas ACR são acumuladas nos contadores em cma.c:521–527, antes de decidir
o retorno/retry. Nenhum contador é apagado entre candidatos; nesta captura
não houve wrap/overflow compatível com o limite de eventos.

Sobra o ramo de `bitmap_find_next_zero_area_off` em **mm/cma.c:477–505**:
não encontra candidato que satisfaça comprimento/alinhamento e encerra antes
de chamar alloc_contig_range. O ret inicial nessa fonte é -ENOMEM, mas o errno
**não foi lido diretamente**; o campo error=0 do módulo não é errno do CMA.

Um retorno ACR hipotético não-EBUSY sem marcar estágio também produziria
contadores zero. O teste mantém esse **contraexemplo explícito**: por isso
zero isoladamente não basta, e a auditoria dos helpers é indispensável.
Não foi introduzida regra genérica que atribua todo NULL ao bitmap.

## Teste adicional da inferência

`quest3/cma-diagnostic/test-cma-null-paths.py` compila o **corpo C real de
cma_alloc** contra mocks/UBSan. Reproduz:

- Busca sem candidato: sequência real observada, zero chamadas ACR.
- Sucesso e falhas de isolamento/migração/teste permitidas pela fonte: não
  produzem a mesma tupla completa.
- EBUSY sem flag no isolate_freepages: gera busy, distinguindo-se do observado.
- Saídas antecipadas: não geram os três eventos.
- Contraexemplo de ACR não-EBUSY sem marcação: pode imitar a tupla, mas não é
  um retorno permitido pelos helpers revisados desta fonte.

É teste fonte/host, não emulação do bitmap runtime, prova formal de CFG ou
validação de todo o binário stock. A suíte total passa com **95 grupos**,
zero falhas/ignorados: um grupo novo para esta análise de caminhos.

## Âncora e execução

Somente o runner diagnóstico foi reancorado ao novo hash **bruto exato**
`6585b88443fb974d60956d5db9801bd47b203e2bb77f1ed23afb4dc563d5515a`,
após comparação e consentimento explícitos. O hash anterior é recusado nos
testes; o motor pequeno mantém sua própria âncora anterior. Não há wildcard,
normalização ou argumento de hash arbitrário.

Mesmo módulo ARM64 revisado, SHA
`772149d8d9dde111700b47a596c40b35fa2d35cc1b9bc108db579c513c79c30a`;
nenhum rebuild, mudança de GFP, proteção ou tamanho. Preflight kernel/config/DT
passou. Boot corresponde à captura DT 02; os intentos/guards anteriores intactos.

O relato de detach/drain foi validado pelo parser e caminho fonte/artefato
executado, não por observador independente. Unload e remoção dos arquivos/
diretório remotos foram confirmados. Nenhum novo comando no Quest após o
encerramento. Nenhuma memória ficou retida para Image/initrd/DT.

## O que ainda não sabemos e o que não fazer

Não foram medidos bitmap bruto, maior janela, número de páginas ocupadas ou
titular das reservas. O resultado não identifica um driver culpado, leak ou
fragmentação específica; não autoriza desligar consumidores, liberar buffers
alheios, remover NORETRY, usar pools dedicados ou repetir tamanhos.

Para descobrir o titular seria necessária evidência distinta de consumidores/
reservas e outro escopo revisado. Para explicar os NULL do boot antigo, seriam
necessários dados daquele boot que não foram capturados.
Não extrapolar esta causa imediata para boot readiness ou capacidade futura.

Evidência privada: `private-diagnostics/cma-diagnostic-runner-review-05/` e
`private-diagnostics/cma-diagnostic-live-05/`. Frames/journal originais
preservados; sem valores privados no relatório público local.
Sem reset, flash, shutdown, payload, handoff, commit ou push.
