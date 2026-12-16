# Ensaio de escrita sintética — confirmado no Quest 3

O intento 01 concluiu as quatro passagens: 6.237 páginas escritas,
6.237 verificadas, 6.237 zeradas e 6.237 relidas com zeros. Foram
25.546.752 bytes por passagem. Tempo da transação no módulo: 34.262.399 ns.
Erro zero, fase 4, pico 3, nenhuma concessão ou referência residual.
Uma inserção e uma remoção normal, com limpeza dos temporários confirmada.
A auditoria local conferiu a enumeração e 21 respostas remotas, os pontos
de controle do boot, o DT e o binário. Guard consumido.

O resultado confirma acesso pela CPU nessas concessões, já devolvidas.
Não houve transferência de Image, initramfs ou DT para os destinos.
Evidências: `runtime-verification.json` e `private-diagnostics/trim5-pattern-live-01/`.

## Escopo e preparação

Uma aquisição nova de 24+2+2 MiB. O módulo usa apenas páginas derivadas dos
handles devolvidos nesta transação. Após validar os metadados, escreve um
padrão fixo que distingue bloco, página e palavra. Relê, zera explicitamente
e confere os zeros antes de devolver a memória. As quatro passagens abrangem
6.237 páginas (25.546.752 bytes); as outras 931 ficam fora das escritas do
módulo. Há revalidação antes de cada passagem e antes da liberação.

Não se supõe que `__GFP_ZERO` chegue ao `post_alloc_hook` da alocação CMA:
`mm/compaction.c:92–106` usa `__GFP_MOVABLE`. Uma leitura CPU consistente não
comprova publicação ao ponto de coerência nem exclusão de DMA.

Erro ou perda de identidade durante o teste congela o estado. Não se tenta
limpar uma faixa de posse incerta. Nesse caso, até 28 MiB podem permanecer
reservados com autorreferência do módulo. O ensaio não grava a Image, o
initramfs ou o DT e não inicia outro kernel.

Verificação offline: quatro passagens, corrupção durante a comparação e
após a zeragem, mudança de referências, guard consumido e falhas de
transporte simuladas. 36 símbolos versionados conferidos. O runner real
permanece vinculado à captura 06. Evidência: `private-diagnostics/trim5-pattern-build-01/`.
