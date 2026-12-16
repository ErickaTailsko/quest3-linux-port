# B0 — pacote documental de decisões do futuro leaf

**Proposta para revisão, não fontes nem contrato novo. B0 PENDING.**
Continua a [consolidação de gates](2026-11-27-evidence-gate-consolidation.md).
Escopo: leitura de documentos e fontes locais existentes; sem preprocessamento,
Kbuild/dry-run, compilação, link, execução de candidato ou operação no Quest.

## 1. Decisões já fixadas e escolhas ainda abertas

| Tema | Base preservada | Decisão ainda necessária antes de fontes |
|---|---|---|
| Interface | ABI v1 VA + comprimento em bytes, void, LP64 permanece vigente | Demonstrar solução integral v1 ou revisar/adotar formalmente outro perfil |
| Geometria externa | Draft v2 de três argumentos não adotado | Não passar S em x2 sob nome/perfil v1 nem usar global escondido |
| Registradores | x0–x3/NZCV; x18/SCS, callee-saved e SP preservados; LR somente PAC revisado | Viabilidade do corpo completo sob o perfil escolhido |
| Caller | Local C conhecido, ligação direta, sem endereço operacional publicado | Estratégia de retenção a confirmar no ELF, não garantia baseada em atributos |
| Init | Recusa incondicional sem alcançar caller/leaf | Revisão futura de todos os caminhos do candidato; nunca chamar para forçar retenção |
| Contexto | Leaf VA com MMU ativa e retorno; não trampoline | Delimitar uma única janela; pré-shutdown não aprova pós-shutdown |
| Operação | Nenhuma sequência DC/barreiras selecionada | Semântica, erratas, G e contexto demonstrados antes de implementação |

Não há escolha automaticamente aprovada nesta tabela. `Continuar` nesta etapa
documental não adota v2, não muda verificadores e não autoriza fontes/build.

## 2. Comparação de fontes: copiar um macro não preserva o contrato

Árvore local `.work/kernel/`, revisão conhecida
`dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`.
Os caminhos abaixo são relativos a essa árvore, não imports autorizados:

| Fonte lida | Observação textual | Consequência para a proposta |
|---|---|---|
| `arch/arm64/include/asm/assembler.h:289–329` | `read_ctr` pode usar alternatives e dado sistêmico; `dcache_line_size` extrai DminLine | Não equivale a ler CTR raw nem autoriza dependência privada |
| Mesmo arquivo, `395–429` | `cvac` pode virar `civac` por `ARM64_WORKAROUND_CLEAN_CACHE`; loop termina com DSB parametrizada | A operação efetiva não é inferida apenas do nome do macro |
| Mesmo arquivo, `403–429` | Soma fim, arredonda início e chega à primeira DC sem teste prévio de size zero | Não é implementação equivalente à exigência zero sem manutenção |
| `arch/arm64/mm/cache.S:171–192` | Caminho privado clean PoC invoca macro com `cvac, sy` e retorna | Precedente de implementação; não API pública ou prova normativa universal |
| `arch/arm64/kernel/cpu_errata.c:258–271,396–403` | Tabela condicional liga workaround a revisões A53 e opções de config | Não prova domínio real de CPUs nem ausência de outras erratas |
| `arch/arm64/kernel/alternative.c:113–134` | Função privada nopatch usa CTR sanitizado e `civac`, justificando erratas A53 | Não autoriza copiar função, operação ou exceção `__nocfi` do chamador |
| `include/linux/compiler_attributes.h:301–305` | `__used` é atributo de compilador | Não prova retenção após Full LTO/link |
| `include/linux/compiler.h:235–243` | `__ADDRESSABLE` cria ponteiro em `.discard.addressable` para referência assembler | Não adotado como mecanismo de retenção; metadata e escape operacional exigem distinção |

A observação de zero é sobre esse macro, não uma alegação de bug ou contrato
zero de todos os callers Linux. Não houve análise executável nem teste de DC.
O futuro leaf precisa tratar todos os retornos, inclusive zero, sob PAC/BTI,
sem depender de que o caller normalmente omita chamadas vazias.

Também não basta acrescentar um teste zero ao macro: continuariam geometria,
overflow, referências privadas, erratas, PAC e contexto sem demonstração.

## 3. Escolhas incompatíveis com o estado atual

| Alternativa | Disposição documental |
|---|---|
| Constante familiar, CWG máximo ou PAGE_SIZE como passo | Não demonstrada; borda/alinhamento não estabelece S |
| CTR raw local como solução universal v1 | Não demonstrada para domínio CPU, heterogeneidade e contexto |
| Consulta pública dentro do leaf | Incompatível com leaf sem calls do perfil vigente |
| Consulta no caller e terceiro argumento | Só no draft v2, requer revisão/adopção explícita; não cabe implicitamente em v1 |
| Global de geometria | Acrescenta dependência/sincronização/lifetime; não aprovada |
| CVAC fixo sem análise de erratas | Não demonstrado só porque o nome corresponde a clean |
| CIVAC fixo como solução “mais forte” | Não aprovado; invalidação/efeitos de borda e contexto exigem revisão própria |
| Copiar alternatives ou usar dado/símbolo privado | Não autorizado; export/CRC e contrato não podem ser fabricados |
| Lock de hotplug mantido através de shutdown | Fora da hipótese delimitada; não usar para fabricar ponte |

S, G, tamanho de página e buffer continuam separados. A garantia DMA oficial
é escopada: não converte 128 ou página em G universal de um leaf manual.
Referências Arm antes tentadas retornaram 403 e seguem não verificadas.

## 4. Evidência mínima para submeter nova decisão B0

1. **Interface:** perfil escolhido explicitamente; explicar como geometria chega
   ao leaf sem input escondido, calls ou ampliação tácita de registradores.
   Se v2 for proposta, revisar contrato/verificador separadamente antes de fontes.
2. **Semântica:** referência normativa acessível para operação/barreiras e seus
   limites, vinculada ao contexto e atributos pretendidos; justificar erratas.
   A fonte Linux acima não substitui esse elo ausente.
3. **Envelope:** justificar S e G e sua validade para o domínio permitido;
   demonstrar cobertura e containment da extensão inteira, inclusive bordas.
4. **Janela:** declarar início/fim das garantias de CPU, mapping, recursos e
   exclusão de writers; aquisição hipotética de lock não prova continuidade.
   Uma janela pré-shutdown não fecha publicação final de handoff.
5. **Caller inerte:** retenção proposta sem caminho de init/endpoints; listar o
   que só o ELF futuro poderá confirmar (BL, referências, retorno e proteções).
   Não exigir prova de ELF inexistente como se já estivesse disponível no B0.

Esses cinco itens são conteúdo para revisão, não autorização de implementação.
Decisão documental coerente ainda não demonstra recursos reais, último uso
observado ou cache físico. B1–B5 e obrigações operacionais permanecem separados.

## Resultado

Detalhada a incompatibilidade zero do macro como atalho e consolidada a pauta
de decisão, sem escolher operação, geometria ou ABI nova. **Não há base para
declarar B0 fechado.** Próximo avanço técnico útil: obter o elo normativo de
operação/barreiras/efeitos e confrontá-lo com o domínio/contexto propostos;
se inacessível ou inconclusivo, registrar a lacuna, sem escolher constantes.

Suíte permanece em 79 grupos, nenhum grupo novo. Progresso ~40% subjetivo.
Evidência: `private-diagnostics/b0-design-decision-packet-01/`.
Sem candidato, build, alteração de loader/controlador, Quest, commit ou push.
