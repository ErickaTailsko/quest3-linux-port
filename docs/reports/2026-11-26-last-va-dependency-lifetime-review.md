# Dependências até o último acesso VA — módulo, stack/SCS e tabelas

Revisão read-only de fontes e ELF histórico. Não implementa pinning, helper,
callback, mapping ou transição. Continuação de
[CB01–CB10](2026-11-26-cache-context-bridge-obligations.md).
**B0 permanece PENDING.**

## 1. Retenção do módulo não cobre todos os objetos

`kernel/module.c:3756–3859` chama init e distingue sucesso/falha. No sucesso,
o módulo vira LIVE, a referência inicial é descartada e init_layout é separado
para liberação posterior com work/RCU (`do_free_init()`, 3734–3747).
Isso ocorre independentemente de o core do módulo continuar presente.

Falha de init segue MODULE_STATE_GOING e free_module. Não usar referência
própria como mecanismo para resgatar um módulo cuja inicialização falhou.
`try_module_get()`/`module_put()` (1133–1164) têm contrato de refcount/estado,
não retêm automaticamente objetos que o módulo aponta, stack de task ou PTEs.
Nenhuma dessas APIs foi chamada nesta revisão.

Um eventual init de recusa continua sem alcançar helper/caller e sem trabalho
assíncrono. A presença offline de uma função no ELF não permite chamá-la depois
de uma inserção recusada. Mesmo carga esperando recusa segue fora do escopo.

## 2. Stack e SCS são dependências diferentes do core do módulo

Na config preparada, VMAP_STACK, SHADOW_CALL_STACK, PAC, CFI, Full LTO e
MODULE_UNLOAD estão habilitados; MODULE_FORCE_UNLOAD desabilitado.
Config não é prova de lifecycle real de uma operação.

`include/linux/sched/task_stack.h:14–18,65–79` adverte sobre ponteiro para stack
de task não-current que pode sair. `kernel/fork.c:427–469` trata refcount/liberação
da stack e chama `scs_release()` ao liberar task. Referência de stack não
equivale a retenção de SCS, task executável, afinidade ou contexto de CPU.

`kernel/scs.c:27–44` aloca SCS via vmalloc; `scs_prepare()` associa ponteiros
à task e `scs_release()` libera/cacha o objeto (104–113,143–154).
O cache per-CPU de objetos SCS livres também tem cleanup de hotplug (85–102).
Isso não significa que hotplug libere automaticamente a SCS ativa de outra task.

`asm/scs.h:9–19` usa x18, e `entry.S:1102–1126` salva/restaura stack, contexto
PAC e SCS em troca de task. A continuidade exige o contexto da task correto;
não basta salvar o valor numérico antigo de x18 ou identificar uma página.

Mesmo leaf sem uso de stack não torna o caller/retorno “stack-free”. PAC usa
o modificador/SP conforme o contrato; os callers C podem acessar sua stack/SCS
antes/depois da chamada. Preservar x18, SP e o retorno continua obrigatório.

## 3. Evidência limitada do ELF histórico

`quest3/module/quest_kexec.ko`, SHA-256
`0ad15a9d9ae707c228e686f590541a046445fbdcd27289a985776fb326884880`:

| Símbolo consultado | Seção observada |
|---|---|
| init_module | .init.text |
| cleanup_module | .exit.text |
| qkx_enter, qkx_roundtrip, qkx_flush_dcache_area | .text |
| code_page, pgd_page, owned, first_desc | .bss |

Os nomes qkx_init/qkx_exit/qkx_execute não foram encontrados nessa consulta.
**Ausência de nome não prova ausência de caminho**, nem que a macro de execução
estivesse desabilitada: aliases, inlining/internalização/LTO exigem análise do
caller/corpo e inputs do build. O Makefile fonte atual declara a macro
experimental; não é prova autenticada do conteúdo compilado no ELF histórico.

Seção .text não prova todo lifecycle/procedência nem revoga a rejeição PAC
histórica do leaf. Ponteiro em .bss não retém o objeto apontado.

## 4. As tabelas privadas não são todas as tabelas do contexto atual

`quest3/module/loader.c:323–354` aloca código, PGD e página de tabela, copia o
código e constrói mapping privado de transição. `qkx_release()` libera páginas
owned e o array vmalloc separadamente.

Na fonte ASM, `transition.S:18–53` muda TCR/TTBR0 antes de SCTLR. Antes dessas
mudanças, manutenção por VA depende do regime/tabelas antigos do kernel.
Os recursos de fixture chamados pgd/pud representam tabelas privadas projetadas;
não comprovam retenção das tabelas que sustentam código, stack/SCS e dados do
kernel ainda em uso. Não extrapolar a partir dos nomes desses recursos.

Também não supor contiguidade física de stack/SCS/array vmalloc nem aplicar
virt_to_phys a qualquer um deles. Não converter CFI jump-table/module address
em endereço físico de entrada por analogia; a revisão de endereço/caller
continua separada. Nenhum destino físico foi calculado para operação real.

## 5. Fechamento mínimo de dependências proposto

| ID | Objeto/garantia a manter até último acesso | O que não fornece esse fechamento |
|---|---|---|
| LV01 | Corpo final do caller/leaf, literais e caminho de retorno; distinguir core/init | Símbolo presente ou refcount do core para memória init |
| LV02 | Imports/instrumentação e providers chamados, com ABI/CFI vivos | depends/CRCs coerentes sem lifetime do provider |
| LV03 | Stack da task correta, frames/retornos e possibilidade de chamadas restantes | Leaf sem frame, endereço SP salvo ou módulo retido |
| LV04 | SCS/PAC da task e preservação de x18/SP até o fim do contrato C | Refcount isolado da stack ou reset manual de x18 |
| LV05 | Dados de controle e objetos apontados: arrays, páginas, descriptors se usados | Ponteiros em .bss, IDs, lista owned ou igualdade de PA |
| LV06 | Mappings e tabelas ativas para todos os VAs ainda acessados | PGD/PUD privados de transição ou snapshot de uma PTE |
| LV07 | Código/tabelas/argumentos da entrada física publicados e retidos em contrato próprio | Validação do leaf com retorno aplicada ao trampoline |
| LV08 | Nenhum teardown/reuso/alias incompatível introduzido por callbacks ou outros CPUs | Uma referência ao módulo ou num_online_cpus()==1 |

Conjunto **retido para acessos do kernel antigo** não é igual ao conjunto
**publicado para a transição/novo kernel**. Não adicionar toda a stack/SCS aos
seis recursos de cache por default, nem afirmar que seis recursos esgotam os
objetos vivos. Não há novas alocações ou números de consumo real nesta revisão.

“Último acesso VA” inclui retornos/logging/instrumentação que ainda podem
ocorrer, não apenas o último DC. IRQ/preempção mascaradas não tornam panic,
logging, exceções ou chamadas restantes automaticamente seguros.

## Estado e próximo gate

LV01–LV08 especificados com fundamento fonte e consulta ELF limitada.
Lifetime real, closure dos callbacks e relação build/execução continuam ausentes.
Nenhum módulo foi inserido, mantido por refcount ou executado.

Próximo gate offline: explicitar no modelo os conjuntos distintos de dependências
retidas e recursos publicados, sem inventar handles, medição de memória ou
admissão por closure de metadados.

Sem grupo novo, candidato/build/Quest ou commit/push. Progresso ~40% subjetivo.
Evidência: `private-diagnostics/last-va-dependency-lifetime-review-01/`.
