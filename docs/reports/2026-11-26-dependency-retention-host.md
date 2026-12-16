# Retenção e publicação — conjuntos distintos no modelo host

Implementados `quest3/layout-review/dependency_retention_review.py` e seu teste.
Perfil `q3-dependency-retention-host-v1`, sem refs, handles, callbacks,
allocators, mappings, cache ou execução no Quest.
Continua a [revisão LV01–LV08](2026-11-26-last-va-dependency-lifetime-review.md).

## Contrato estreito de labels

Recebe os seis registros de recurso do ledger host e uma tupla imutável de até
64 nós, com até 16 dependências por nó. O grafo fornecido deve ser acíclico;
essa restrição é do perfil de requisitos, não julgamento sobre todo grafo de
objetos Linux, que pode conter ciclos.

Raízes de último VA, raízes de publicação, conjunto retido, conjunto publicado
e fase declarada de init são inputs separados. Os seis nós de publicação são
ligados exatamente por kind/allocation_id aos recursos fornecidos.

O fechamento de último VA precisa alcançar core do módulo, provider, task,
stack, SCS, tabelas ativas e dados de controle como papéis distintos, além dos
recursos que precisam ser publicados. PGD/PUD privados não substituem o papel
active-tables. Todos os nós declarados devem ser contabilizados nesse fechamento.

A publicação tem exatamente as seis raízes de recursos; seu fechamento não
pode introduzir silenciosamente objetos do kernel antigo. Os conjuntos
retained_nodes/published_nodes devem coincidir com os fechamentos respectivos.
Objetos podem estar retidos **e** publicados, mas os dois conjuntos não são iguais.

## Exemplo sintético executado

Fixture com 13 labels retidos: sete papéis do kernel antigo e seis recursos
de publicação. Os seis recursos também pertencem ao conjunto retido.
Esses números **não são páginas/objetos medidos nem mínimo real do sistema**:
um único label pode representar várias páginas ou dependências omitidas.

`runtime_retained_bytes` e `runtime_published_bytes` são None. Não estimar
novo consumo, somar labels ao pedido CMA ou tratar providers como recursos
adquiridos. A validação básica dos registros vem do ledger existente, sem
introduzir eventos de publicação ou afirmar que já foram publicados.

## Init e garantias ausentes

module-init no fechamento é recusado sob post-init-claim: reter o core não
retém memória init liberada. Sob init-not-returned-claim, pode haver descrição
aritmética coerente, mas a fase não é verificada. Isso não permite chamar helper
em init de recusa, inserir módulo ou criar worker/callback.

Global somente PENDING/REJECT. Fechamento dos dados fornecidos não demonstra
inventário real completo, lifecycle, refs, mapping ou ponte de contexto.
`dependency_inventory_complete`, `dependency_lifetime_verified`,
`module_phase_verified`, `temporal_retention_evaluated`, ownership e runtime
admission permanecem falsos. Não existe aquisição/release de referências.

## Regressões executadas

- Conjuntos distintos e seis vínculos exatos de kind/allocation_id.
- Remoção de cada label retido e cada label publicado; extras/orphans.
- Dependências ausentes, duplicadas, mutáveis, fora de limites e ciclos.
- Stack/SCS/tabelas ativas ausentes ou com papéis trocados.
- Stack adicionada à publicação por raiz ou dependência.
- Memória init após init, com preservação das flags falsas no caso pré-init.
- Replay, permutação e substituição coerente de todos os IDs ainda PENDING,
  sem prova de inventário/lifetime.

Suíte completa: **77 grupos aprovados, zero falhas/ignorados**.

## Próximo gate

Ligar as dependências declaradas às fases de último uso e às regras de
invalidação, sem tratar o snapshot de um grafo como pin contínuo.
Closure dos callbacks, código final/build e recursos reais continuam ausentes.

B0 PENDING; progresso ~40% subjetivo. Sem candidato/build/Quest ou commit/push.
Evidência: `private-diagnostics/dependency-retention-host-01/`.
