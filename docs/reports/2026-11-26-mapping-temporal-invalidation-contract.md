# Evidência de mapping — contrato documental de invalidação temporal

**Especificação, não mecanismo operacional nem modelo temporal implementado.**
Perfil proposto `q3-mapping-temporal-invalidation-draft-v1`.
Continua o [binding estático](2026-11-26-staging-mapping-binding-host.md).
Nenhum modelo existente foi reinterpretado como prova temporal. B0 PENDING.

## 1. Evidência fonte que impede presumir continuidade

`arch/arm64/mm/pageattr.c:22–50` altera PTEs e faz flush de TLB.
`change_memory_common()` (53–108) impõe restrições de VM area e, com rodata_full,
pode aplicar alteração RO/RW também ao linear map das páginas. Chama ainda
`vm_unmap_aliases()` para aliases lazy. Não é setter genérico de qualquer VA.

`mm/memory.c:2487–2527,2616–2642` percorre entradas, chama callbacks e pode
parar por erro; o caminho não fornece rollback geral das entradas já visitadas.
Isso **não prova** alteração parcial em toda chamada que falha. Exige separar:
recusa pré-efeito demonstrada, alteração conhecida e conclusão/efeitos incertos.
Código de retorno sozinho não permite concluir estado anterior intacto.

`mm/vmalloc.c:1785–1805` documenta aliases lazy e TLBs que podem referenciar
uma página de uso anterior. A garantia de `vm_unmap_aliases()` limita-se à
camada vmap, não a aliases de usuário, DMA ou outros mecanismos.
Não usar essa função como certificado universal de ausência de aliases.

`vunmap()` (2370–2386) remove mapping; `__vunmap()` (2254–2295) distingue
remoção de mappings e liberação de páginas. Mapping e allocation lifetime
continuam propriedades separadas, com release correspondente ao contrato real.

`mm/memory_hotplug.c:1767–1805` inclui remoção de memmap/mappings/recursos no
processo de remoção de memória. A config preparada habilita MEMORY_HOTPLUG,
MEMORY_HOTREMOVE, HOTPLUG_CPU e RODATA_FULL_DEFAULT_ENABLED. Isso não demonstra
que esses eventos ocorreram em um recurso específico no Quest.

## 2. Unidade de evidência proposta

Cada descrição precisaria identificar: contexto boot/attempt, recurso/handle,
alias/intervalo, traduções e atributos, configuração/CPU/MMU pertinente, fase e
fronteira de observação. Essas referências são índices para conferir coerência,
**não pins, timestamps confiáveis, autorização ou prova de execução**.

O envelope inteiro e todos os aliases relevantes precisam de cobertura.
Uma fotografia de uma PTE ou de uma base VA não abrange automaticamente o
recurso inteiro, outras CPUs/TLBs ou o intervalo temporal até seu uso.

## 3. Matriz de invalidação

| Evento declarado ou evidenciado | O que deixa de ser reutilizável | Regra fail-closed proposta |
|---|---|---|
| Alteração de tradução/PTE ou remap | Relação VA/PA e cobertura anterior da faixa afetada | Marcar descrição stale; não validar uso posterior com snapshot antigo |
| Permissão/cacheability/shareability alterada | Contrato de acesso e atributos dos aliases afetados | Incluir efeitos sobre aliases, não apenas o VA do pedido |
| Criação/remoção de alias | Inventário e exclusão de writers anteriores | Não tratar remoção de um alias como prova de inexistência dos demais |
| Unmap/invalidação de direct map | Acessibilidade/lifetime do VA correspondente | Não interpretar handle de páginas como retenção automática do mapping |
| Release/migração/reuso do recurso | Identidade e lifetime da extensão | Mesmo PA ou allocation_id reapresentado não reabre a descrição anterior |
| Offline/remoção de memória | Premissas de presença/memmap/mapping do recurso atingido | Requer contrato específico; não depender só de pfn_valid antigo |
| Mudança do domínio de CPUs/feature relevante | Geometria/contexto usados pelo passo e envelope | Não preservar garantia apenas por pin de migração do caller |
| Mudança de tabelas/MMU/regime de tradução | Significado de VA, atributos e permissão anteriores | Não carregar uma garantia virtual para execução física/MMU-off |
| Última escrita alterada por qualquer alias/DMA | Cobertura de publicação anterior do conteúdo | Mesmo mapping estável não conserva um clean como atual |
| Tentativa de mudança com efeitos não determinados | Continuidade e estado de todos os dependentes potencialmente afetados | FROZEN_UNKNOWN; erro/timeout não implica rollback |
| Interrupção, journal falho ou lacuna de observação | Completude/ordem da evidência posterior | Congelar; sem consultas/cleanup/retry automáticos para “confirmar” |
| Fronteira de shutdown sem ponte de contexto revisada | Aplicabilidade da evidência pré-fronteira à fase seguinte | CONTEXT_REVIEW_REQUIRED; não afirmar que todos os PTEs necessariamente mudaram |

Interseção/escopo desconhecidos não são “disjuntos”: conservar o bloqueio de
todos os dependentes potencialmente afetados. Um evento comprovadamente fora
da faixa só pode ser excluído com domínio e dependências demonstrados.

Flush de TLB isolado não é por si prova de mudança de mapping, nem de publicação
D-cache/I-cache. A invalidade proposta é da **reutilização da evidência** quando
suas premissas mudam ou ficam desconhecidas, não uma alegação de que todo fence
destrói fisicamente uma tradução.

## 4. Estados de revisão, não estados de hardware

- `DESCRIBED`: há uma descrição estática consistente, ainda sem prova real.
- `STALE_DECLARED`: evento conhecido contradiz premissa da descrição.
- `CONTEXT_REVIEW_REQUIRED`: cruzamento de fronteira sem justificativa de uso
  do mesmo contrato no novo contexto.
- `FROZEN_UNKNOWN`: conclusão/efeitos ou observação insuficientes.
- `TERMINAL`: fim da descrição ou falha terminal, sem eventos posteriores.

Nenhum desses estados significa mapping vivo, autorização ou hardware seguro.
Sem evento observado, a ausência de mudança permanece PENDING; não vira
“estável” por default. Uma lista completa de eventos alegados não prova que
nenhum evento foi omitido.

Repetir snapshot/hash, aumentar um epoch declarado ou assinar registros não
restaura lifetime. Nova observação/contexto exigiria revisão e autorizações
próprias, não um comando automático de rebaseline, release ou retomada.
Timeout não garante término do trabalho remoto; não iniciar ação concorrente
para reparar/limpar com base apenas na espera expirada.

## 5. Relação com os modelos atuais

O binding atual aplica uma fotografia declarada a escritas e PoC em índices
diferentes, mantendo `mapping_continuity_verified=False`. Sua timeline exige
claim de global-shutdown antes de PoC. Ela **não** demonstra a ponte de contexto
da última linha da matriz. Um futuro perfil temporal deve tratar essa obrigação
explicitamente, sem fazer o teste antigo virar prova de contexto.

Não escolher permissões RW→RX, trocar páginas ou segurar locks através do
shutdown para satisfazer um modelo. W^X, CFI/SCS/PAC/BTI e ausência de APIs de
retomada operacional continuam requisitos independentes.

## 6. Negativos especificados para uma futura camada host

Ainda não implementados nesta etapa:

- Uso de snapshot antigo após evento de alteração intersectante.
- Mesmo ID/PA após release/reuso; epochs/hashes coerentes sem evidência.
- Alteração declarada em um alias que atinge outro alias/linear map.
- Conclusão desconhecida seguida de read/cleanup/retry/rebaseline.
- Snapshot reordenado ou combinado de fases distintas.
- Uso pós-shutdown com apenas descrição pré-shutdown.
- Evento alegadamente disjunto com escopo/interseção desconhecidos.
- Timeline declarada sem mudanças que continua sem provar observação completa.

Próximo passo host possível: modelo de estados **de revisão** com esses
negativos, separado do controlador e sem admissão, clocks confiáveis ou
substituição de prova física por metadados.

Sem grupo novo nesta revisão. Sem candidato/build, chamadas set_memory/vunmap,
memória física, Quest, commit ou push. Progresso ~40% subjetivo.
Evidência: `private-diagnostics/mapping-temporal-invalidation-contract-01/`.
