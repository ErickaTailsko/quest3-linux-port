# Trim5: transformação e verificação em páginas

`stream.c` trabalha sobre uma única página de 4 KiB fornecida pelo chamador,
além do estado dos hashes e da geometria. Não recebe um ponteiro de destino.
Exige handles distintos e estáveis para Image, initrd e DT. Uma falha invalida
a sequência. O chamador precisa assegurar a origem imutável, acesso síncrono
exclusivo e a validade de cada mapeamento durante toda a operação.

1. CHECK: SHA-256 de cada arquivo original e do conteúdo transformado, incluindo
   zeros. O DT06 preparado de 698.776 bytes entra com dois campos zerados.
   Apenas nesse modelo fixado por hash os offsets 3824 e 3804 correspondem
   ao início e ao fim exclusivo do initrd. O teste reconstrói as propriedades
   pelo nome e compara a árvore resultante independentemente.
2. COPY: repetir sobre as mesmas fontes, conferir os hashes e fornecer as
   páginas de saída na ordem estabelecida. O chamador ainda precisa efetuar
   as cópias; avançar o estado não confirma que uma escrita ocorreu.
3. READ: conferir o SHA-256 das 6.237 páginas relidas contra CHECK.
   `STREAM_OK` não comprova publicação de cache ou capacidade de boot.

`python3 quest3/trim5-stream/test-stream.py --real` usa memfds selados em
host, os arquivos reais, a alocação simulada e OpenSSL no lugar da SHA do
kernel. Rejeitou cinco corrupções: fonte DT, segunda leitura do initrd,
Image relida, preenchimento do initrd e campo do DT relido. Conferência
independente de 25.546.752 bytes. O processo Python e os destinos simulados
usam memória adicional. Os objetos ARM64 com Full LTO foram compilados,
não executados. Nenhum arquivo foi enviado ao Quest.

## Limites do exame de páginas

`review.c` examina as 7.168 páginas das concessões completas. A expectativa
de referências vem de `mm/compaction.c:92–106`, `mm/page_alloc.c:2359–2400`
e `:3421–3435`: páginas CMA separadas, buddy de ordem 9 sem `__GFP_COMP`.
Não se deve liberar individualmente as páginas interiores do buddy.

`arch/arm64/include/asm/memory.h:361–378` faz conversões aritméticas.
`arch/arm64/mm/init.c:263–291` verifica se o PFN é válido, com tratamento
distinto para seções hotplug. Não são consultas às permissões atuais da PTE.
`include/linux/mm.h:1336–1376` trata pins via GUP, não inventaria outros
escritores, firmware nem o SMMU. Uma observação positiva não habilita escrita.

Evidência final: `private-diagnostics/trim5-map-build-01/`. A pasta
`private-diagnostics/trim5-stream-01/` contém as compilações preliminares.
