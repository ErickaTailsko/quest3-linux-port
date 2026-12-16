# CWG sanitizado — limite superior condicional e tratamento de zero

**Revisão textual da fonte existente; B0 PENDING.**
Continua a [leitura normativa Arm](2026-11-27-arm-cache-normative-review.md).
Sem modelo novo, fonte candidata, mudança de ABI/verificador, preprocessamento,
Kbuild/dry-run, compilação/link, operação de CPU/cache ou acesso ao Quest.

## 1. Cadeia efetivamente lida

Árvore `.work/kernel/`, revisão
`dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`.
Referências abaixo relativas à árvore:

| Local | Evidência textual |
|---|---|
| `arch/arm64/kernel/cpufeature.c:159–176,374–388` | CWG é campo unsigned de 4 bits, `FTR_HIGHER_OR_ZERO_SAFE`, visible/strict; DminLine usa `FTR_LOWER_SAFE` |
| `arch/arm64/include/asm/cpufeature.h:37–42` | Comentário do tipo: “Bigger value is safe, but 0 is biggest” |
| `arch/arm64/kernel/cpufeature.c:752–776` | Retorno começa em zero; se cur ou new é zero, permanece zero; caso contrário escolhe máximo numérico |
| Mesmo arquivo, `834–896,954` | Inicialização de SYS_CTR_EL0 usa campos da tabela e publica sys_val; não converte CWG zero em 128 ou 2 KiB |
| Mesmo arquivo, `393–397` | Registro CTR usa `no_override`, objeto estático inicialmente zerado |
| Mesmo arquivo, `990–1019,1144–1145` | Updates reduzem campos diferentes antes da comparação strict; CWG não possui ramo especial que descarte zero |
| Mesmo arquivo, `1234–1242` | Leitor público retorna sys_val; ID não encontrado retorna zero |
| `arch/arm64/kernel/cpuinfo.c:387,414–418` | reg_ctr vem de effective cachetype; cpuinfo_store_cpu chama update_cpu_features |
| `arch/arm64/include/asm/cache.h:119–131` | Effective cachetype pode ajustar IDC; corpo lido não altera CWG |
| `arch/arm64/kernel/smp.c:233–247` | Verifica capabilities e depois armazena CPU info antes de online |

`FTR_STRICT` não significa que o reducer rejeita um encoding reservado ou que
sys_val é imutável: check_update atualiza primeiro e compara com boot depois.
Warning/taint não é autorização nem recusa universal de todos os caminhos.
O leitor não devolve handle/lock, geração ou promessa de estabilidade.

## 2. Relação entre encoding e limite de tamanho

O texto oficial arquivado define CWG como log2 de words do máximo afetado por
eviction modificada, DC clean e DC invalidate. CWG zero não informa o tamanho:
na ausência da alternativa de determinar o máximo nos Cache Size ID Registers,
assume-se o máximo arquitetural de 512 words, 2 KiB. Valores acima de 9 são
reservados na versão lida.

Para esta demonstração documental, definir **B(c)** apenas como limite
arquitetural de tamanho, em bytes, não envelope alinhado nem valor observado:

- c = 0: B(c) = 2.048, pela alternativa conservadora documentada.
- 1 <= c <= 9: B(c) = 4 × 2^c.
- c > 9: fora das premissas; não atribuir tamanho aprovado.

Definir a redução R(a,b) lida na fonte:

- Se a = 0 ou b = 0, R(a,b) = 0.
- Caso contrário, R(a,b) = max(a,b).

Para a,b válidos, **B(R(a,b)) = max(B(a),B(b))**:

1. Sem zero, B é crescente nos encodings 1–9, logo o máximo numérico preserva
   o maior limite.
2. Com zero, a redução retorna zero, cujo limite 2.048 é pelo menos o de
   qualquer encoding válido; inclusive c=9 também corresponde a 2.048.

Por indução, para uma sequência não vazia de entradas válidas incorporadas
pela inicialização/redução descrita, o resultado conserva o máximo de B.
Zero é absorvente; reaplicar entrada não reduz o limite. Não é prova de
execução da função compilada, inventário completo de CPUs ou estado runtime.

Exemplos exclusivamente aritméticos, não leituras do Quest:

| a | b | R(a,b) | B do resultado |
|---|---|---|---|
| 4 | 5 | 5 | 128 bytes |
| 5 | 9 | 9 | 2.048 bytes |
| 0 | 5 | 0 | 2.048 bytes |
| 9 | 0 | 0 | 2.048 bytes |
| 0 | 0 | 0 | 2.048 bytes |

Uma agregação ingênua `max(0,5)=5` seguida de decodificação daria 128 e perderia
o tratamento conservador do zero. **Esse não é o reducer encontrado no Linux.**
Não alegar bug observado de agregação nem necessidade de patch.

## 3. Validação e temporalidade não vêm da redução

O reducer lido não rejeita CWG 10–15: manipula o campo de 4 bits e compara
valores. Logo, sua propriedade condicional não autoriza aceitar qualquer
conteúdo do registro só por ter vindo de read_sanitised_ftr_reg.
O resultado zero do registro inteiro por ID desconhecido também não autentica
um CTR cujo campo CWG seja zero. Identidade do registro e leitura válida são
premissas separadas do decoding.

O agregado cobre entradas efetivamente incorporadas; não descobre todos os PEs
participantes de uma futura janela de manutenção. Adicionar uma entrada pode
ampliar B ou tornar zero o encoding. Uma cópia antiga do resultado não cresce
automaticamente com sys_val. CPUs que saíram também podem deixar no agregado
um limite conservador, sem demonstrar domínio atual exato.

Mesmo se B já for máximo, isso não prova estabilidade de S, erratas, atributos,
mappings ou ausência de writers. Não inferir lock através de shutdown, pin de
migração, ponte de contexto ou observação contínua a partir desta álgebra.

## 4. Não confundir com cache_line_size e fallback DMA

`arch/arm64/include/asm/cache.h:87–99` lê CWG local e implementa:
se não zero, decodifica; se zero, retorna ARCH_DMA_MINALIGN, definido como 128.
`arch/arm64/kernel/cacheinfo.c:20–27` prefere coherency_max_size quando disponível
e usa esse fallback caso contrário. Esse caminho não é o decoder conservador
B(c) acima e não é equivalente a extrair CWG do CTR sanitizado.

`arch/arm64/kernel/cpufeature.c:3012–3018` ainda registra warning de CWG local
zero assumindo ARCH_DMA_MINALIGN. Esse diagnóstico não converte a constante
em limite normativo universal de clean/invalidate de um leaf manual.

Isso não demonstra defeito observado no Quest nem invalida o contrato DMA
Linux no seu domínio. Impede apenas transplantar o valor de fallback como
prova genérica de G, ignorando as premissas e a alternativa arquitetural.
Também não usar CWG máximo como passo S: o mínimo de cobertura permanece outra
obrigação, com estratégia/interface ainda não resolvidas.

## 5. Disposição e próximo gate

**Questão documental parcialmente resolvida:** o tratamento higher-or-zero
preserva o limite de tamanho sob encodings válidos, domínio incorporado e
premissas arquiteturais explicitados. Não é necessário fingir que toda
agregação sanitizada ignora o significado de zero.

Ainda não há G alinhado demonstrado: um máximo de bytes não prova sozinho
posição/alinhamento dos efeitos em VA/PA, tradução, containment das bordas,
system caches e erratas da operação efetiva. Posse e retenção reais permanecem
ausentes. Não aprovar helper, ABI v2, B0 ou uso pós-shutdown por esta conclusão.

Próximo gate documental: buscar a regra arquitetural que liga limite de
tamanho ao bloco/alinhamento efetivamente afetado e confrontar a hipótese de
envelope com traduções e operação escolhida para estudo. Sem esse elo, não
elevar B(c) a G nem ampliar o modelo 16–256 para 2 KiB por conveniência.

79 grupos existentes, nenhum novo grupo/modelo; progresso ~40% subjetivo.
Evidência: `private-diagnostics/cwg-sanitised-upper-bound-review-01/`.
Sem candidato/build/loader/Quest/commit/push.
