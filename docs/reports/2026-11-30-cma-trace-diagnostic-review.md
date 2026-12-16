# Diagnóstico CMA por tracepoints — revisão e modelos host, sem carga

## Resultado desta etapa

Confirmada uma rota **candidata** por APIs públicas para observar eventos CMA
nativos sem debugfs, kprobe, kallsyms ou campos privados de struct cma.
Implementados classificador e modelo de lifetime **somente no host**, em
`quest3/cma-diagnostic/`. Nenhum módulo de observação foi implementado,
compilado ou carregado; nenhum evento real novo foi capturado.

O diagnóstico dos dois NULL anteriores continua indeterminado. Esta etapa
prepara evidência para um intento futuro, não reconstrói telemetria ausente.

## APIs, ABI e símbolos

Na fonte `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`:

- `kernel/tracepoint.c:763–773`: for_each_kernel_tracepoint enumera somente
  a tabela nativa do kernel. Não precisa vasculhar módulos ou endereços.
- `include/linux/tracepoint-defs.h:32–41`: nome/pointer do objeto tracepoint
  pertencem à API, não ao layout privado do CMA. Usar somente o nome para
  seleção, sem editar key/funcs/iterator ou chamar iterator manualmente.
- `tracepoint_probe_register` e unregister operam sob mutex no processo
  registrador; não chamar essas funções dentro de callback.
- Symvers stock fornecido contém for_each_kernel_tracepoint, register,
  unregister, tracepoint_srcu, synchronize_srcu e synchronize_rcu, todos
  vmlinux/EXPORT_SYMBOL_GPL com CRCs registrados na evidência privada.
- cma_alloc_start/busy_retry/finish/info não têm símbolos de tracepoint
  individualmente exportados. Usar a enumeração pública e exigir exatamente
  um objeto de cada nome; ausência/duplicata rejeita antes de armar.

Prototypes vêm de `include/trace/events/cma.h`, **com void *data adicional
como primeiro argumento do callback**:

| Evento | Argumentos depois de data |
|---|---|
| cma_alloc_start | const char *name, unsigned int count, unsigned int align |
| cma_alloc_busy_retry | const char *name, unsigned long pfn, const struct page *page, unsigned int count, unsigned int align |
| cma_alloc_finish | Idêntico ao busy_retry |
| cma_alloc_info | const char *name, const struct page *page, unsigned int count, unsigned int align, struct cma_alloc_info *info |

Mesmo nome não prova ABI runtime. Tipos e layout públicos precisam ser
confrontados com o perfil stock exato e protegidos por compile-time checks,
além da inspeção do futuro ELF. CRC das APIs genéricas **não versiona
automaticamente o prototype de cada evento**.

## CFI — não confundir tipagem com enforcement

O visitor de enumeração deve ter a assinatura exata
`void (struct tracepoint *, void *)`; callbacks devem passar pelas checagens
tipadas `check_trace_callback_type_*` do header, antes da conversão requerida
pela API genérica void *probe. Não usar casts de funções incompatíveis para
silenciar CFI, nem __nocfi novo.

Há uma limitação explícita na **fonte kernel existente**:
`include/linux/tracepoint.h:247` e `310` marcam wrappers/iterators de tracepoint
com __nocfi. Não é uma mudança proposta, mas impede alegar que a chamada
iterator→callback esteja coberta por enforcement CFI apenas porque o módulo
foi compilado com CFI. As proteções do candidato continuam exigidas, e a ABI
exata permanece obrigação independente. Nenhuma exceção nova foi introduzida.

## Contexto e filtro — requisitos antes da implementação

`__DO_TRACE` desabilita preempção em torno da chamada; o callback herda o
contexto do chamador (`tracepoint.h:179–216`, documentação tracepoints).
Logo:

- Nada de allocator, printk, sysfs, mutex, sleeps ou sincronização no callback.
- Buffer core fixo, no máximo 64 eventos sanitizados; saturação/inconsistência
  invalida o diagnóstico, não provoca escrita fora do buffer ou wrap silencioso.
- Copiar somente campos escalares permitidos de info durante o callback.
  Não reter/dereferenciar page, info ou strings de terceiros após o retorno.
  PFNs/endereço de task/página não entram no relatório público.
- Filtrar por task exata da futura chamada e gate de captura publicado antes
  dela, mais nome linux,cma e geometria fixa. PID/comm sozinhos não são vínculo
  suficiente. Ignorar outras tasks antes de tocar no registro do intento.
- Recusar interrupção/nesting na task alvo. **Não usar in_atomic() como filtro
  genérico**, pois a própria infraestrutura desabilita preempção no callback.
- Single-writer por task só é aceitável após excluir interrupções/nesting e
  rever publicação/acesso concorrente do gate; modelo host não prova isso.

Um observador passivo em outro módulo não conhece automaticamente a task de
um futuro insmod. Nome/pool/count também podem coincidir com outros consumidores.
Por isso a hipótese preferida para revisão é **captura delimitada em torno de
uma chamada fixa no mesmo futuro módulo**, não um listener global indefinido.
Isso exigiria novo ensaio de alocação e autorização específica, ainda não dado
por esta revisão.

## Registro e lifetime — requisito de segurança

Plano de ordem para um futuro candidato:

1. Descobrir/validar os quatro objetos; preparar storage core e relatório.
2. Obter self-reference **antes do primeiro registro**.
3. Registrar uma vez cada callback exato, anotando somente os sucessos.
4. Se todo setup for válido, publicar gate/task, fazer a futura operação
   autorizada, fechar gate. Sem rearm/retry.
5. Desregistrar em ordem inversa, uma vez por sucesso. Não tocar em callbacks
   alheios, não passar probe NULL para remover conjuntos.
6. Depois do último detach bem-sucedido, executar
   `tracepoint_synchronize_unregister()` em contexto de processo.
   O inline chama synchronize_srcu e synchronize_rcu, ambos necessários.
7. Só então congelar/publicar o diagnóstico final e liberar a self-reference,
   também condicionada à ausência de posse residual de páginas.

O registro pode já expor o callback antes de retornar ao caller; os dados e
o código core precisam estar prontos mesmo com gate desarmado.
Retornar erro de init após registro parcial sem detach+drain liberaria código
ainda chamável pelo kernel. Se detach falhar/conclusão for incerta, conservar
registro/core/self-pin, retornar módulo residente e impedir unload normal.
Sem endpoint de retry ou forced unload. `__exit` não pode vetar unload.

Na fonte, unregister retorna status e pode instalar um stub ao falhar alocação
de uma tabela menor (`tracepoint.c:248–313`, `417–480`). Não presumir ausência
de callback apenas por não aparecer no relatório; conferir status e grace period.
`tracepoint_synchronize_unregister` pode bloquear, sem deadline duro prometido.

## Informação que os eventos permitem — e a que falta

Ordem padrão neste allocator: start → zero ou mais busy_retry → finish → info.
Há saídas antecipadas que não emitem essa sequência.

- busy_retry só ocorre depois de ret=-EBUSY de ACR: evidência positiva de
  candidato tentado, não de esgotamento do bitmap.
- info com err_iso/err_mig/err_test positivos identifica etapas de falha
  **encontradas**, não necessariamente a única causa ou a última.
- Uma alocação pode ter falhas em candidatos anteriores e terminar com sucesso.
- NULL com todos os contadores zerados continua indeterminado: o evento não
  traz errno final nem todos os outros caminhos incrementam os contadores.
- Trace/direct report discordantes, eventos faltando, overflow ou lifecycle
  incompleto rejeitam a classificação.

O classificador implementa essas regras sobre dados hipotéticos. Seus campos
detach/drained são declarações de entrada, **não prova de unregister/SRCU/RCU**.
Mesmo quando aceita uma fixture, bitmap_exhaustion_proven, errno conhecido,
capacidade máxima e boot_ready permanecem falsos.

## Próximos gates — nenhum foi antecipado

Revisão fonte concluída no escopo documental/host; candidato runtime ainda não
aprovado. Antes de executar:

- Implementar callbacks/core/gates e falhas parciais em fonte separado.
- Testar corpos C efetivos com mocks, nesting/interrupção/corridas e erros de
  setup/detach/report; revisar a ponte do modelo para memória/RCU reais.
- Build stock O=/M= separado, imports/CRCs/proteções/CFI/retention e disassembly;
  checagens públicas de ABI e nenhuma referência a campos privados CMA.
- Runner com artefato exato, relatório estendido e cleanup condicionado também
  a callbacks removidos/drenados, não só held/pinned de páginas.
- Novo intento/escopo explicitamente revisado antes de carga ou pedido de RAM.

Suíte host: **91 grupos aprovados**, zero falhas/skips; um novo grupo cobre
classificação e lifetime modelados. Nenhum novo diagnóstico real de hardware.
Evidência privada: `private-diagnostics/cma-trace-diagnostic-review-01/`.
90 grupos anteriores preservados; nenhum journal/guard reutilizado.
Sem comando Quest, build de módulo, alteração de proteção, commit ou push.
