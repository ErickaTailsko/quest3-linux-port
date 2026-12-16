# Consolidação de evidência e gates — 2026-11-27

## Conclusão e limites

**B0 PENDING; nenhuma admissão operacional.** Última suíte: 79 grupos host,
zero falhas/ignorados. Progresso ~40% (faixa subjetiva 35–45%), não medição,
probabilidade de boot ou previsão de prazo. Esta consolidação não adiciona
modelo, não aprova helper nem altera contratos.

O [binding mais recente](2026-11-26-staging-dependency-binding-host.md)
preserva os resultados independentes: contexto REJECT, lifetime declarado
PENDING, composição REJECT. A rejeição por falta de ponte demonstrada não
prova destruição dos mappings ou impossibilidade de boot.

Classes de trabalho abaixo, **não permissões**:

- **D — documental/host:** revisão de material existente e consistência declarada.
- **C — candidato offline futuro:** fontes/caller e artefatos finais ligados ao
  build; criar fontes, preprocessar, Kbuild/dry-run, compilar ou linkar exige
  escopo separado e revisado. Nenhuma dessas ações está autorizada aqui.
- **R — recursos/execução:** posse, handles, mappings atuais, isolamento e efeitos
  reais; exigem protocolo específico e nova autorização antes de qualquer
  aquisição, consulta ao Quest, transferência, inserção ou handoff.

Uma obrigação pode exigir C e R. PASS local, hash, CRC, assinatura, ID ou
snapshot não converte D em C/R demonstrado.

## L01–L14: contrato do leaf

Referência normativa do projeto:
[contrato de aceitação](2026-11-18-cache-leaf-acceptance-contract.md).
Nenhum critério está globalmente aprovado para um novo candidato inexistente.

| ID | Evidência existente no escopo D | Falta / classe necessária |
|---|---|---|
| L01 | Âncoras de kernel/config/toolchain e ELF histórico identificadas | Relação completa inputs/comandos/ELF do candidato: C |
| L02 | ABI v1 VA + bytes, void especificada; draft v2 separado | Declaração/corpo/caller finais coerentes: C; v2 não adotado |
| L03 | Regras de ligação direta e revisão histórica | Destino efetivo do caller conhecido no ELF final: C |
| L04 | Parser e política de referências/escape | Inventário de referências de código/dados do candidato: C |
| L05 | Config estrita e política sem bypass | Comandos e caller final conservando CFI/Full LTO: C |
| L06 | Verificador de entrada BTI e negativos | Entrada/aliases efetivos do novo símbolo: C |
| L07 | Perfil de registradores e inspeção limitada host | Todos os caminhos finais sem clobbers fora do contrato: C |
| L08 | Checagem PAC; leaf histórico REJECT por PAC ausente | Assinatura/autenticação/retorno de todos os caminhos: C |
| L09 | Parser ELF bounded e casos negativos | ELF final íntegro, símbolos/aliases/ranges revisados: C |
| L10 | Política imports/CRCs/providers; exports públicos encontrados | Imports/versions/comandos efetivos preservando proteções: C; provider vivo: R |
| L11 | Revisões CTR/hotplug/cacheinfo/DT e modelos S/G/página | Estratégia demonstrada de geometria, CPUs/errata: D+C; estabilidade aplicável: R |
| L12 | Modelos de cobertura; contrato DMA Linux oficial de escopo limitado | Semântica normativa operação/barreiras ainda incompleta: D+C; publicação física: R |
| L13 | Perfil sem efeitos ocultos e recusa de instruções desconhecidas | Corpo/dependências finais completos: C |
| L14 | Timeline, mapping temporal e grafo/lifetime declarados | Contrato específico de chamada: D+C; posse, continuidade e exclusão de writers/DMA: R |

Stride S, envelope de efeitos G, página e buffer de streaming permanecem
distintos. `cache_line_size()`/CTR sanitizado e alinhamento DMA não demonstram
automaticamente passo seguro, G ou erratas. As tentativas de texto oficial Arm
retornaram 403: não contam como manual verificado.
`dma_sync_single_for_device()` não é substituto universal do leaf.

## M01–M10: mapping e aliases

Base: [obrigações](2026-11-25-mapping-alias-obligations.md),
[projeção](2026-11-25-mapping-projection-host.md),
[binding estático](2026-11-26-staging-mapping-binding-host.md) e
[invalidação temporal](2026-11-26-mapping-temporal-review-host.md).

| ID | Evidência D | Falta / classe necessária |
|---|---|---|
| M01 | Identidades/conjuntos de recursos declarados | Aquisição autorizada, objeto original e extensão retida: R |
| M02 | Domínios VA/PA/DMA e unidades separados no modelo | Conversões efetivas do caminho final: C; relação atual: R |
| M03 | Projeção por segmentos do envelope inteiro | Traduções reais de toda a extensão: R; consumidor final: C |
| M04 | Atributos/permissões declarados checados | Atributos efetivos e compatibilidade: R |
| M05 | Conflitos de aliases fornecidos recusados | Inventário completo e estabilidade dos aliases reais: R |
| M06 | Fases de escrita/publicação descritas | Código final sem enfraquecer W^X/proteções: C; mappings atuais: R |
| M07 | Retenção/lifetime modelados separadamente | Refs e lifetime de páginas/mapping/provider/código: R, com desenho C |
| M08 | Ordem e cobertura de escritas/PoC declaradas | Última escrita real e ausência de writers/DMA posteriores: R |
| M09 | Fronteiras exigem revisão de contexto independente | Ponte específica: D+C; validade do VA até último uso: R |
| M10 | Mudanças/unknown tornam evidência stale/frozen | Observação completa de mudanças e continuidade: R |

## CB01–CB10: ponte de contexto

Base: [obrigações da ponte](2026-11-26-cache-context-bridge-obligations.md).
Precedente kexec fonte não habilita a rota stock nem autoriza transplantar
`__nocfi`. O probe legado que reescreve code_page após shutdown não é a
timeline host, que só permite escrita de código/tabelas antes de seal.

| ID | Evidência D | Falta / classe necessária |
|---|---|---|
| CB01 | Ordem fonte/revisões e origens de timeline | Caminho/caller final ligado ao build: C; execução do intento: R |
| CB02 | Closure de conjuntos retidos/publicados distintos | Protocolo de retenção: C; handles/lifetime e impacto CMA/buddy: R |
| CB03 | Envelopes VA/PA declarados ligados ao staging | Mappings atuais estáveis durante shutdown: R |
| CB04 | Revisão capabilities e atualização CTR no hotplug | Política/locks finais: C; domínio CPU estável: R |
| CB05 | Ordem lógica de writes fornecidos | Contratos/callbacks: D+C; quiescência real DMA/SMMU/writers: R |
| CB06 | Cobertura declarada e seal | Bytes/código finais: C; publicação e retenção reais: R |
| CB07 | Linux DMA revisado; limitação normativa Arm registrada | Operação/errata/barreiras: D+C; aplicabilidade e efeito físico: R |
| CB08 | Separação último VA/entrada física | ABI/assembly/tabelas finais: C; estado CPU e transição: R |
| CB09 | Freeze terminal e proibição de falso rollback modelados | Protocolo final: D+C; logs recuperáveis/completion inequívoca: R |
| CB10 | Proteções obrigatórias mantidas como política | Artefatos finais: C; ausência de substituição/teardown no intento: R |

## LV01–LV08: dependências até último VA

Base: [revisão de lifetime](2026-11-26-last-va-dependency-lifetime-review.md),
[retenção](2026-11-26-dependency-retention-host.md) e
[último uso](2026-11-26-dependency-lifetime-host.md).
169 pares vítima/consumidor testam o grafo fornecido, não o inventário real.

| ID | Evidência D | Falta / classe necessária |
|---|---|---|
| LV01 | Distinção core/init e ELF histórico | Corpo/caller/retorno finais: C; lifetime até último acesso: R |
| LV02 | Closure declarada de providers | Imports/instrumentação finais: C; providers efetivamente vivos: R |
| LV03 | Stack/task como dependências próprias | Usos finais: C; stack correta retida até último acesso: R |
| LV04 | SCS/PAC separados de refcount do módulo | Caminho final preservando x18/SP: C; lifetime task/SCS: R |
| LV05 | Nós de dados e propagação transitiva de perdas | Dados apontados/inventário final: C; objetos efetivamente retidos: R |
| LV06 | Tabelas ativas distintas das privadas de transição | Dependências finais: C; traduções/tabelas ativas estáveis: R |
| LV07 | Seis recursos de publicação separados do kernel antigo | Contrato próprio da entrada: C; publicação/retenção reais: R |
| LV08 | Invalidação declarada e unknown terminal | Callbacks/caminhos completos: C; ausência de teardown/reuso real: R |

Marcador de último uso não autoriza release; fim da timeline não descobre
último acesso oculto. Refcount de core não retém init, stack, SCS ou dados
apontados. Nenhuma contabilização real de páginas/bytes foi demonstrada.

## Ordem dos próximos gates e condições de parada

1. **B0 continua PENDING:** fechar proposta documental de ABI v1, geometria/
   envelope/errata e estratégia de caller/retorno/retenção. Não criar candidato
   para substituir decisões ausentes. Outro modelo/label não fecha evidência R.
2. Somente com escopo específico revisado, considerar C sob B1–B5 do
   [plano isolado](2026-11-19-cache-leaf-isolated-build-plan.md). Um eventual
   artefato continuará offline-inspection-only, init de recusa, sem endpoints,
   allocators ou chamadas de plataforma; até inserção para falhar é proibida.
3. Só depois de protocolo próprio e nova autorização considerar trabalho R.
   Estudar CMA padrão para Image e buddy separado para initrd/DT não concede
   posse. Trim3 requer 32 MiB CMA, toda capacidade nominal, sem folga comprovada.
4. Integração de endereços retornados, staging operacional, isolamento/shutdown,
   entrada ARM64, watchdog/QMP/RPMh, âncora independente e logs finais continuam
   gates próprios. BusyBox/USB ECM e equivalência funcional pública não provados.

Unknown completion, interrupção ou falha de journal congela ações seguintes,
inclusive reads/cleanup automáticos; timeout não cancela trabalho remoto.
Não há backend ADB vivo, rota runtime ou helper aprovado.

## Registro desta consolidação

Somente relatório e atualização dos resumos; sem novo grupo de teste.
Evidência local: `private-diagnostics/evidence-gate-consolidation-01/`.
Sem fontes candidatas, preprocessamento, Kbuild/dry-run, compilação/linkedição
de candidato, alteração do loader, Quest, commit ou push. Publicação inicial
permanece em `be2d3eeedc19341dd63059ab9add80b816418685`; avanços posteriores
continuam locais e não são automaticamente reproduzíveis de um clone público.
