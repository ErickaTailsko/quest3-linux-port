# Retenção temporária do trim5 — confirmada no Quest 3

Ensaio 01: pausa medida de 102.747.927 ns entre duas verificações SHA-256
bem-sucedidas dos três destinos. Cada uma das seis passagens percorreu 6.237
páginas (25.546.752 bytes). As duas amostras de DminLine sanitizado indicaram
64 bytes. Tempo da transação no módulo: 954.494.366 ns. Erro zero, fase 4,
pico de três blocos. Zeragem verificada, nenhum bloco ou autorreferência
residual. Uma inserção e uma remoção normal; temporários removidos.

A auditoria local conferiu a enumeração e 21 respostas remotas, inclusive
os pontos de controle do boot. Guard consumido. Evidências:
`runtime-verification.json` e `private-diagnostics/trim5-retain-live-01/`.
O resultado não mede retenção durante shutdown ou transição de kernel.

## Preparação e escopo

O módulo privado usa os mesmos três arquivos fixados por hash do ensaio
de staging. Adiciona uma segunda comparação com os hashes calculados antes
da cópia, sem reler as fontes para estabelecer uma nova referência.
Uma única solicitação `msleep(100)` separa as leituras. `wait_ns` mede
o intervalo observado; não é um prazo máximo. Uma espera menor que 100 ms
não comprova a duração solicitada. O registro de posse continua vivo,
com conferência de metadados antes e depois da pausa. Ao fim, zeragem,
confirmação dos zeros e devolução dos blocos em ordem inversa.

Se a verificação falhar, o módulo pode preservar a autorreferência e até
28 MiB com conteúdo parcial. A transferência pode deixar um arquivo privado
se a conclusão for incerta. Não repetir, remover à força ou limpar após
perda de confirmação. O artefato de 24.673.528 bytes inclui o DT privado,
mantido exclusivamente em `private-diagnostics/trim5-retain-build-01/`.

## Cache: o que o ensaio mede

O relatório registra somente o tamanho derivado de DminLine do CTR sanitizado
antes e depois da espera; zero indica amostra indisponível. A desmontagem
confirma duas consultas do mesmo ID, uma espera de 100 ms e medição com
`ktime_get`. Amostras iguais não excluem mudanças intermediárias, não fixam
CPU e não delimitam a granularidade dos efeitos de manutenção. As extensões
usadas têm 5.920, 146 e 171 páginas, com MDC de 4.096 bytes nos comprimentos.
Isso resolve apenas a aritmética de bordas para granularidades que dividem
uma página, não a prova de que a plataforma atende a essa hipótese.

Revisão da árvore stock e da tabela de exports:

- `arch/arm64/mm/flush.c:70–75`: `flush_dcache_page` limpa uma marca.
- `arch/arm64/mm/cache.S:27–69`: `__flush_icache_range` visa coerência
  de instruções e dados; pode omitir a limpeza de dados conforme IDC.
  Não equivale ao clean até PoC exigido em `Documentation/arm64/booting.rst`.
- `__clean_dcache_area_poc` está na árvore, mas não na tabela de exports.
- `drivers/gpu/drm/drm_cache.c:155–178`: `drm_clflush_virt_range` é exportada,
  mas o ramo não x86 emite erro e aviso. Não usar para este fim.

Sem operação de cache, quiescência, transição ou retenção após o ensaio.
A comparação detecta diferenças visíveis nos instantes de leitura; não
prova ausência de DMA nem estabilidade entre as amostras.

## Evidências

`test-stage.py --real`: arquivos reais em arrays locais com tempo e CTR
simulados, 15 casos adicionais incluindo corrupção de cada destino durante
a pausa e referência alterada. O verificador ELF (`joint=True, stage=True,
retain=True`) confirmou os 40 símbolos versionados e rejeitou seis mutações.
Os testes de integração e de transporte usam apenas simulações. O runner
exige DT06 exato, módulo fixo e registro de uso único separado.
