# Ponte de contexto: escrita, shutdown e manutenção — evidência exigida

Revisão source-only. Não implementa ponte, candidato, helper ou handoff.
Continua a [composição temporal](2026-11-26-staging-temporal-binding-host.md).
**B0 PENDING. Nenhum claim booleano ou receipt substitui as obrigações abaixo.**

## 1. Precedente fonte: shutdown de CPUs não significa MMU já desligada

Na árvore local, `kernel/kexec_core.c:1170–1186` descreve a sequência normal
de kexec: restart_prepare, migração, re-enable de hotplug, machine_shutdown
e machine_kexec. `arch/arm64/kernel/process.c:115–127` exige desligamento
completo das CPUs secundárias, não apenas um pin loop em RAM.

`arch/arm64/kernel/machine_kexec.c:144–211` copia o código de relocação,
publica D/I-cache, faz flush de listas/source pages e, no caso apropriado,
de segmentos já posicionados, antes de cpu_soft_restart. Logo, a fonte
sustenta a **possibilidade de uma janela de manutenção por VA após o shutdown
de CPUs e antes de desativar a MMU**.

Isso não comprova que um mapping arbitrário continua válido. O código depende
do protocolo kimage, páginas de controle e contexto próprios.
CONFIG_KEXEC, CONFIG_KEXEC_FILE e CONFIG_CRASH_DUMP estão desabilitados na
config stock preparada. A sequência não é API operacional disponível só por
existir na árvore e não autoriza habilitar KEXEC ou importar funções privadas.

`cpu-reset.h:16–29` instala idmap e usa um caminho __nocfi específico.
`cpu-reset.S:28–50` exige execução em identity mapping e altera SCTLR antes
do salto físico. Não transplantar essa exceção CFI, assembly ou endereços para
o candidato; o contrato leaf local de chamada direta/retorno é diferente.

## 2. Fronteiras distintas: não as colapsar num flag shutdown_done

`kernel_restart_prepare()` (`kernel/reboot.c:74–80`) chama notifiers e
device_shutdown. Seu retorno não certifica DMA quiet de todos os dispositivos.
`migrate_to_reboot_cpu()` (221–237) altera afinidade/hotplug, não publica RAM.
O caminho de reboot ordinário (247–257) inclui syscore_shutdown; não presumir
que todo caminho kexec/loader faça exatamente essa mesma composição.

Na entrada ARM64, `Documentation/arm64/booting.rst:153–187` exige DMA quiet,
registradores/DAIF/EL adequados, MMU off, ausência de I-cache stale e Image
limpa até PoC; também distingue system caches que respeitam manutenção por VA.
Esse é contrato de boot Linux, não uma cópia verificada do manual ISA Arm.
Não fecha sozinho a semântica/erratas do helper.

## 3. Fonte legada não é a timeline host

`quest3/module/loader.c:626–657` ainda contém resolução privada/casts para
shutdown; não são promovidos a chamadas admitidas com CFI.
Em 779–842, descreve preparo, migração, shutdown de CPUs, atividade RPMh
opcional, teste pós-shutdown opcional, IRQ/preempção e flush de owned[].

O bloco opcional 817–828 faz teste e depois **reescreve code_page** com
memset/memcpy após o shutdown. A publicação posterior precisa considerar essa
última escrita. O modelo atual só aceita code/table writes antes do seal:
portanto ele não é transcrição desse modo nem prova de que a imagem executada
corresponda a esse fonte.

O loop final limpa owned[], não os destinos retornados hipotéticos dos novos
modelos. Não inferir que cobre Image/initrd/DT reais só porque o modelo tem
seis recursos. `transition.S:18–53` muda TCR/TTBR0 e depois SCTLR; manutenção
de VA do kernel e execução física pertencem a contratos distintos.

Nada disso foi executado nesta revisão. Comentários históricos sobre sintomas
ou resultados não são evidência de uma execução nova ou de boot no Quest 3.

## 4. Obrigações da ponte e limites de fechamento host

| ID | Garantia necessária | O que o host pode revisar | O que permanece dependente de recursos/contexto reais |
|---|---|---|---|
| CB01 — caminho exato | Fonte/config/ELF/caller e fase específica ligados ao mesmo intento | Flags, ABI, comandos, call graph e ordem fonte | Vínculo com execução autorizada e providers efetivamente vivos |
| CB02 — recursos retidos | Todos os payloads, código, tabelas, stack/SCS e dados do helper vivos até seu último acesso | Pares de aquisição/release e lifetime projetado | Handles reais, posse/impacto do CMA/buddy, ausência de teardown |
| CB03 — VA até último DC | Envelope VA completo com traduções/atributos corretos no regime ainda ativo | Projeções e dependências/aliases declarados | Mappings atuais e sua estabilidade durante callbacks/CPU shutdown |
| CB04 — domínio CPU | CPUs participantes e estabilidade de geometria/contexto até manutenção | Política de capabilities/hotplug e lock ordering | Estado relevante e ausência de mudança fora do protocolo |
| CB05 — sem writers/DMA | Última escrita por todos os aliases/engines antes de publicação final | Callbacks, contratos de dispositivos e ledger de writes | Quiescência DMA/SMMU e writers reais, não apenas retorno de device_shutdown |
| CB06 — código final | Bytes finais e tabelas publicados; nenhuma reescrita omitida após seal | Cobertura e pontos de última escrita, inclusive modo de teste | Readback/publicação real e lifetime da entrada |
| CB07 — semântica DC/I-cache | Operação/erratas/barreiras e system caches adequados a esse contexto | Fonte, referências normativas e ELF | Aplicabilidade das premissas à plataforma e publicação física |
| CB08 — troca de regime | Manutenção VA termina antes de perder o mapping; idmap/entrada próprios corretos | ABI/assembly, tabelas descritas e boot protocol | Estado final de CPU e transição real, sem extrapolar de roundtrip |
| CB09 — observação/falha | Último checkpoint confiável e política pós-fronteiras sem falso rollback | Protocolo de logs/recibos e controles negativos | Logs finais recuperáveis e completion inequívoca da operação autorizada |
| CB10 — proteções | CFI/SCS/Full LTO/MODVERSIONS/PAC/BTI preservados em todo o caminho | Build efetivo e inspeção de artefatos | Ausência de substituição/teardown fora da evidência ligada ao intento |

Essas obrigações não ficam satisfeitas por um `bridge_verified=True`,
num_online_cpus()==1, IRQs/preempção desabilitados, hash igual ou snapshot_id
repetido. Locks de hotplug/memória não devem ser mantidos através de shutdown
sem demonstrar ausência de ciclo; nenhum protocolo desses foi implementado.

Há dependências source/arquiteturais revisáveis offline, mas CB02–CB09 incluem
lacunas reais de recursos/plataforma. Modelos coerentes não as fecham.
Nenhuma nova aquisição, sondagem, leitura de PTEs ou teste no Quest decorre
automaticamente deste documento; exige escopo e autorização específicos.

## 5. Disposição

Rejeição temporal atual continua correta para a reutilização não demonstrada.
O precedente nativo impede concluir simplesmente “shutdown torna manutenção VA
impossível”, mas não fornece uma ponte pronta para o loader do Quest.

Próximo gate offline: revisar o conjunto mínimo de dependências de código,
stack/SCS e tabelas que deve sobreviver até o último acesso VA, sem converter
endereço de módulo/CFI jump table em destino físico por suposição.

Sem grupo novo, candidato/build/Quest ou commit/push. Progresso ~40% subjetivo.
Evidência: `private-diagnostics/cache-context-bridge-obligations-01/`.
