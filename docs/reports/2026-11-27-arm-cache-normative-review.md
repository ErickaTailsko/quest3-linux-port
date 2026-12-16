# Texto oficial Arm acessível — DC, CTR e DSB

**Pesquisa documental somente leitura. B0 PENDING.**
Continua o [pacote de decisões B0](2026-11-27-b0-design-decision-packet.md).
Nenhuma operação, ABI, implementação ou valor de geometria foi adotado.

## 1. Origem e aquisição

As páginas frontend de Arm retornaram nesta consulta apenas o shell da aplicação
“Documentation – Arm Developer”, sem o texto técnico. Isso não é manual lido
nem contradiz os 403 arquivados em consultas anteriores.

O HTML do frontend identifica publicamente
`https://documentation-service.arm.com/documentation/` como serviço de documentos.
O índice público `ddi0601/latest` respondeu com versão **2026-09**, revisão 1,
`isConfidential: false`, conteúdo e links para os tópicos. Foram seguidos esses
links versionados, sem login, cookies, execução de JavaScript ou contorno de acesso.
`ddi0602/latest` forneceu o índice público correspondente para DSB.

Fontes efetivamente lidas:

- [CTR_EL0, DDI0601, 2026-09](https://documentation-service.arm.com/documentation/ddi0601/2026-09/AArch64-Registers/CTR-EL0--Cache-Type-Register?lang=en&rev=1)
- [DC CVAC, DDI0601, 2026-09](https://documentation-service.arm.com/documentation/ddi0601/2026-09/AArch64-Instructions/DC-CVAC--Data-or-unified-Cache-line-Clean-by-VA-to-PoC?lang=en&rev=1)
- [DC CIVAC, DDI0601, 2026-09](https://documentation-service.arm.com/documentation/ddi0601/2026-09/AArch64-Instructions/DC-CIVAC--Data-or-unified-Cache-line-Clean-and-Invalidate-by-VA-to-PoC?lang=en&rev=1)
- [DSB, DDI0602, 2026-09](https://documentation-service.arm.com/documentation/ddi0602/2026-09/Base-Instructions/DSB--Data-synchronization-barrier-?lang=en&rev=1)
- [Protocolo de boot AArch64 Linux 5.10, RST oficial](https://www.kernel.org/doc/html/v5.10/_sources/arm64/booting.rst.txt)

As respostas JSON e o HTML decodificado de base64 foram preservados localmente.
Texto extraído é conveniência, não substitui HTML para tabelas, expoentes ou
pseudocódigo. A primeira leitura do formato JSON falhou por esperar wrappers
incorretos; os bytes foram preservados e decodificados sem repetir a coleta.
Tentativas de caminho não encontrado e shell frontend não contam como evidência
normativa. Não foram baixados executáveis nem scripts para execução.

## 2. O que agora possui base primária verificável

| Tópico | Texto oficial observado | Limite da inferência |
|---|---|---|
| CVAC — Purpose | “Clean data cache by address to Point of Coherency.” | Não demonstra operação efetiva sob todo regime/controle de traps |
| CIVAC — Purpose | “Clean and Invalidate data cache by address to Point of Coherency.” | Clean e clean+invalidate não viram operações intercambiáveis por conveniência |
| VA — ambos | “No alignment restrictions apply to this VA.” | Não significa efeito limitado ao byte, nem dispensa envelope/posse |
| Tradução — ambos | Tradução VA→PA pode ser necessária e pode gerar fault | VA aritmético/coerente e retorno void não garantem execução sem abort |
| CTR DminLine [19:16] | Log2 do número de words na menor linha dos caches de dados/unificados afetados entre PE e endpoint | Base para estudar cobertura S, não maior efeito G nem domínio CPU estável |
| CTR CWG [27:24] | Log2 do número de words do máximo de memória sobrescrita por eviction modificada, cleaned por DC clean ou invalidated por DC invalidate | É limite arquitetural relevante para efeitos; não passo mínimo do loop |
| CTR CWG zero | Sem informação; assumir máximo arquitetural de 512 words (2 KiB), ou determinar pelo máximo nos Cache Size ID Registers | Zero não significa granule zero nem autoriza constante sem premissas |
| CTR CWG reservado | Valores acima de `0b1001` são reservados | Não interpretar qualquer encoding como geometria aprovada |
| DSB — descrição | Barreira que assegura completion de memory accesses; opções limitam Memory Effects e maintenance operations ordenadas | Não estabelece ownership, última escrita, exclusão DMA ou publicação observada |

As páginas DC incluem caminhos de trap e tratamento como NOP condicionais.
Não inferir que um deles ocorre no Quest nem que todos os recursos de 2026
existem no alvo. O pseudocódigo chama `AArch64_DC`; sua semântica completa e
as condições auxiliares não foram todas revisadas nesta etapa.

DSB distingue opções e classes, inclusive nXS condicionado a feature.
Não interpretar `ST`, `LD`, `ISH`, `SY` ou nXS como equivalentes nem substituir
uma pela outra por nome. O texto acessado não basta para aprovar sozinho toda
a sequência de manutenção, atributos e mudança de regime do nosso handoff.

## 3. Consequência nova para G — condicional, não valor do Quest

Antes faltava citação Arm verificada para o significado de CWG. Agora existe:
o campo tem relação normativa explícita com clean/invalidate, não é apenas
estatística de cacheinfo ou “um tamanho maior”.

Isso permite estudar um **limite de efeitos fundamentado em CWG**, incluindo
o fallback arquitetural documentado quando CWG é zero. Não demonstra ainda:

1. Qual valor aplicável foi obtido para cada PE do domínio autorizado e como
   sua validade permanece estável até a última manutenção.
2. Se o valor sanitizado Linux preserva o limite necessário e trata corretamente
   ausência de informação; não assumir isso só pelo nome do leitor.
3. Como o limite de tamanho se converte no envelope alinhado G usado pelos
   modelos, considerando posição, tradução, atributos, níveis/system caches
   e possíveis erratas. Um limite de tamanho não prova sozinho containment
   em um intervalo alinhado específico.
4. Que páginas/extensões inteiras desse envelope pertencem ao intento e ficam
   retidas/exclusivas até uso. Mesmo arredondamento correto não adquire memória.

Não adotar 2 KiB como G universal, PAGE_SIZE como S ou CWG como passo.
O modelo sintético de linhas 16–256 não cobre automaticamente 2 KiB; não foi
ampliado nem reetiquetado. Nenhuma fixture mede CTR ou cache do Quest.

## 4. Contrato Linux de entrada, não implementação do leaf

O protocolo oficial Linux 5.10 exige: DMA-capable devices quiescentes; MMU off
na entrada; I-cache sem entradas stale correspondentes ao Image; faixa do Image
cleaned até PoC. Com system cache/coherent masters, diz que isso tipicamente
exige manutenção VA em vez de set/way. Distingue system caches que respeitam
operações VA arquitetadas dos que precisam ser configurados e desabilitados.

Também exige domínio de coerência comum, podendo depender de inicialização
IMPLEMENTATION DEFINED. Logo, o contrato não permite reduzir publicação a um
loop DC e uma DSB, nem supor que `device_shutdown()` satisfaz quiescência.
Esse texto tampouco estende automaticamente sua frase sobre Image a todos
os recursos ou demonstra a transição entre último VA e entrada MMU-off.

## 5. Disposição e próximo gate

Avanço real: fontes primárias Arm de CTR/CVAC/CIVAC/DSB agora verificáveis e
arquivadas, superando parcialmente a limitação anterior de acesso. A versão
2026-09 deve ser confrontada com arquitetura/features efetivas do alvo; não é
prova de que todo detalhe moderno se aplica ao kernel/plataforma stock.

Próxima revisão somente documental: confrontar a semântica CWG zero/máximo
com a agregação sanitizada local e explicitar se ela preserva um upper bound,
sem adotar ABI v2, constante ou protocolo operacional. Sem essa relação,
geometria pública disponível continua insuficiente para B0.

L11/L12/L14, contexto, erratas e publicação real continuam sem aprovação.
79 grupos host existentes, nenhum novo grupo/modelo; ~40% subjetivo.
Evidência: `private-diagnostics/arm-cache-normative-review-01/`.
Sem candidato, preprocessamento/build, loader, dispositivo, commit ou push.
