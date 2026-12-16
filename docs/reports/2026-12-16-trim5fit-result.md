# Trim5: concessão física de 24 MiB observada no Quest 3

O ensaio autorizado 01 identificou o CMA padrão e obteve 6.144 páginas
contíguas de 4 KiB. A faixa passou nas verificações de alinhamento de 2 MiB
e limites do pool. A única chamada externa a `cma_alloc` levou 17,501616 ms.
A única chamada a `cma_release` devolveu o handle original com sucesso em
0,846823 ms. Tempos do módulo nesta execução, não limites de duração.

O relatório indica `pair-observed`, erro zero, `held=0`, `pinned=0`.
Uma inserção e uma remoção normal. Ausência do módulo e remoção dos
temporários confirmadas. A auditoria local conferiu a enumeração e 21 respostas
remotas com tokens, hashes e status, incluindo os checkpoints de boot.
Guard consumido; nenhuma repetição. Evidência privada: `private-diagnostics/cma-trim5fit-live-01/`.

O tamanho efetivo do trim5 é 24.248.320 bytes, 917.504 bytes (896 KiB)
abaixo da concessão. O ensaio demonstra capacidade naquela ocasião, sem
testar escrita ou leitura de payload. A faixa foi devolvida; não há endereço
reutilizável, garantia de repetição nem posse atual. O resultado não explica
por si só as recusas anteriores em outros boots.

## Próxima etapa separada

Revisar offline a aquisição e retenção conjunta da Image, do initramfs e
do DT. Exigir handles originais e respectivos pares de liberação, validação
de limites e não sobreposição, reversão das aquisições parciais e preservação
do estado em caso de dúvida. O ensaio de capacidade não é um loader.
Publicação de cache, quiescência, entrada ARM64, USB e logs reais permanecem
pendentes. Não houve boot alternativo, reset ou flash.
