# Geometria exposta a um processo AArch64

## Quest 3 — amostra real 01

Uma execução como usuário `shell`, sem root, informou **DminLine = 64 bytes,
CWG = 64 bytes e HWCAP2_MTE = 0**. O Linux não anunciou MTE a esse processo.
O DminLine coincide com as duas observações sanitizadas do ensaio de retenção.
CWG não havia sido coletado naquele ensaio. A leitura atual não determina
a geometria de cada CPU, o MAIR, os atributos das páginas anteriores ou a
estabilidade durante uma transição. Não fixa o passo de manutenção.

Foram conferidas 12 conclusões, incluindo identidade do executável, resposta
e remoção do arquivo e diretório temporários. Registro de uso único consumido;
evidência local em `private-diagnostics/trim5-el0-live-01/`.

## Preparação emulada

`python3 quest3/layout-review/test-cache-el0.py` usa GCC AArch64 e QEMU
user-mode 11.1.3. Teste opcional, separado da suíte portátil. O perfil
`max` é dependente da versão. Resultados exclusivamente emulados:

| Perfil | DminLine (bytes) | CWG (bytes) | HWCAP2_MTE |
|---|---:|---:|---:|
| cortex-a53 | 64 | 64 | 0 |
| max | 32 | sem informação (0) | 1 |

O teste inicial supôs incorretamente 64 bytes para ambos. Os dois perfis
agora têm expectativas distintas. Zero em CWG não significa efeito nulo.
O objeto de `cache-el0.c` contém uma leitura de CTR_EL0; o executável
estático final de 532.368 bytes também passou nos dois perfis.
Registro local: `private-diagnostics/trim5-el0-build-01/verification.json`.

## O que pode ser observado

- `arch/arm64/kernel/traps.c:495–512`: Linux pode emular CTR_EL0 com o
  valor visível a EL0. Uma amostra não identifica se houve emulação,
  não inventaria todas as CPUs e não substitui o CTR sanitizado do kernel.
- `arch/arm64/kernel/cpufeature.c:2394–2406,2533–2535`: o recurso interno
  e a divulgação de MTE ao processo têm critérios relacionados, mas
  consultar AT_HWCAP2 não lê MAIR nem descritores do mapeamento linear.
- `arch/arm64/kernel/cpuinfo.c:258–265`: o grupo de identificação examinado
  expõe MIDR e REVIDR, não CWG. `CONFIG_DEBUG_FS` está desativado no stock;
  `CONFIG_GENERIC_PTDUMP` não oferece por si só `kernel_page_tables`.
- `mm/memory.c:2487–2558,2879–2887`: `apply_to_existing_page_range` não
  preenche lacunas, mas percorre caminhos `*_none_or_clear_bad`, marca
  modificações e exige contexto de tabelas adequado. Não foi adotada como
  interface passiva. `init_mm` não consta nos exports revisados.

O diagnóstico não demonstra publicação até PoC, exclusão de DMA ou boot.
