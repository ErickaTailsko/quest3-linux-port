# Inspeção de metadados do trim5 — concluída no Quest 3

O ensaio autorizado 01 verificou as 7.168 páginas das três concessões.
`metadata_ok=1`, erro zero, fase 4, pico 3, `held=0` e `pinned=0`.
Tempo medido pelo módulo para a transação: 11.318.126 ns. Uma inserção e
uma remoção normal. A auditoria conferiu a enumeração e 21 respostas remotas,
incluindo os pontos de controle do boot, o DT bruto e a limpeza dos temporários.
Guard consumido. Evidência: `private-diagnostics/trim5-map-live-01/` e
`runtime-verification.json`.

As faixas foram devolvidas. O resultado vale para as páginas observadas
naquela execução. Não houve teste de escrita ou leitura dos arquivos no
Quest. Uma operação futura deve revalidar as próprias concessões.

## Escopo e preparação

Uma transação de 24+2+2 MiB com a mesma geometria do ensaio conjunto.
Somente após retenção das três concessões, validar o tamanho atualizado do
DT e examinar referências, flags, mapeamentos observáveis e a conversão de
ida e volta de cada uma das 7.168 páginas. Não ler nem escrever o conteúdo
das páginas pelo módulo. O próprio alocador pode migrar ou inicializar páginas.

Sucesso exige `metadata_ok=1`, erro zero, fase 4, pico 3, nenhuma referência
ou bloco retido, remoção normal e limpeza confirmadas. Se a identidade ou
posse for incerta, o ensaio pode manter o módulo e até 28 MiB residentes.
Fase 6, relatório contraditório ou conclusão incerta bloqueiam comandos
posteriores, inclusive limpeza. Sem retry, alteração de tamanho ou remoção
forçada. Um resultado positivo não prova permissões de escrita nem DMA seguro.

`Q3_METADATA_ONLY` exclui `stream_step` do módulo. Verificação offline:
`tools/verify-buddy-trial-module.py`, `verify(..., joint=True, metadata_only=True)`,
com este diretório como `core` e `trial`. Saídas `.work/trim5-map-src-01/`
e `.work/trim5-map-stock-01/`. O ELF tem 36 símbolos versionados conferidos.
O runner usa o DT06 bruto fixado pela revisão anterior, um hash próprio de
módulo e um novo guard. Nenhuma autorização é consumida pela preparação.

Testes: transporte simulado, nove relatórios produzidos pelo C com decisões
de inspeção simuladas, teste separado de `review.c` sobre 7.168 páginas
sintéticas, quatro substituições ELF rejeitadas. Evidência privada:
`private-diagnostics/trim5-map-build-01/`.
