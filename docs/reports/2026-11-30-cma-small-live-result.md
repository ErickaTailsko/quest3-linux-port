# Ensaio real CMA — 2 MiB adquiridos e devolvidos no Quest 3

## Resultado observado

**Primeiro ensaio real do novo fluxo concluído com sucesso.** O intento 03
passou pelo preflight, transferiu/carregou o módulo exato uma vez, observou
aquisição/liberação de 2 MiB e confirmou a remoção do módulo e arquivos remotos.

| Item | Resultado |
|---|---|
| Artefato | `q3_cma_small.ko`, 290.808 bytes |
| SHA-256 | `6f14aed728153e3a6f91c4799ad5b0bee3886e8531a47d55a4c016dfc01075b4` |
| Identidade do CMA padrão | Observada pelo módulo, ligada ao descritor/nome esperado |
| Aquisição | Uma chamada cma_alloc, **512 páginas / 2.097.152 bytes** |
| Alinhamento de base | 2 MiB, ordem 9 em páginas |
| Faixa retornada | Validada pelo módulo dentro do descritor esperado |
| Tempo observado da API alloc | 1.856.511 ns, aproximadamente 1,857 ms |
| Liberação | Uma chamada cma_release, retorno true |
| Tempo observado da API release | 33.958 ns, aproximadamente 0,034 ms |
| Estado residual no relatório | held=false, pinned=false, error=0 |
| Inserção / remoção | **1 / 1**, sem retry |
| Módulo/endpoint depois | Ausência confirmada |
| Arquivo/diretório remoto | Removidos com hash/identidade e completion confirmados |
| Boot | Mesmo ID nos checkpoints; sem reset solicitado |

Foram 22 passos com completion conhecido e retorno zero. O relatório bruto
foi conferido por schema/token/coerência/hash; os originais ficam privados.
O PA não foi publicado pelo módulo nem observado independentemente; a checagem
de faixa é evidência do fluxo fonte/artefato/relatório executado, não uma segunda
medição física.

Esses tempos são deste intento, não deadline, benchmark representativo ou
garantia de repetição. CMA pode migrar/reclaim, bloquear e tentar internamente
outros candidatos. Não foi tocado conteúdo de payload por este módulo.

## O que este marco fecha — e o que não fecha

Deixaram de ser apenas hipóteses host, **neste intento/boot/tamanho**:

- Carga do artefato stock com as proteções e imports revisados.
- Identidade default-CMA observada pelo caminho público do módulo.
- Retorno de uma aquisição real de 2 MiB e devolução por seu par tipado.
- Caminho normal de self-reference, relatório e unload, seguido de cleanup.

Não foram demonstrados todos os caminhos de erro no hardware, equivalência
integral do binário stock, disponibilidade de 31,25/32 MiB, retenção prolongada
ou continuidade através de shutdown. Nenhum destino ficou retido para Image.
Não houve readback de payload, manutenção/publicação de cache, DMA isolation,
CPU/device shutdown, mudança de watchdog/QMP, flash ou handoff.

O teste não habilita o loader de endereços fixos, o controlador de identidade
antigo ou uma rota de boot. B0 do cache-leaf permanece PENDING.
Os intentos parados 01/02, sua evidência e guards foram preservados.

Resumo atual: `quest3/cma-small-allocation/runtime-verification.json`.
O `build-verification.json` anterior continua sendo o registro histórico
offline do build; não foi reescrito para atribuir a ele observações posteriores.

## Próximo limite concreto: tamanho versus alinhamento

Rechecado o Image trim3 existente, sem novo build:

- SHA `215c0baf386deb0dc7f8f584dae0ce8bd757b8fb4055482c9942c1fe4c99c5f4`.
- Arquivo: 31.152.640 bytes; header image_size: **32.768.000 bytes / 31,25 MiB**.
- text_offset=0; base alinhada em 2 MiB.
- Perfil host vigente arredonda o pedido para **32 MiB** e continua exigindo
  esse tamanho em `returned_layout.py:127–147`. Não foi alterado.

Há uma alternativa a revisar antes de exaurir os 32 MiB ou reconstruir Image:
**separar alinhamento da base e comprimento solicitado**. A API CMA recebe count
em páginas e align como ordem de alinhamento, não exige genericamente que count
seja múltiplo de 512. Para este Image com offset zero:

| Pedido | Páginas | Capacidade nominal restante do pool de 32 MiB |
|---|---:|---:|
| Perfil atual: 32 MiB | 8.192 | 0 |
| Alternativa page-rounded: 31,25 MiB | **8.000** | **786.432 bytes / 768 KiB** |

Base arquitetural e fonte já disponíveis:

- Protocolo Linux ARM64 exige base/offset apropriados e pelo menos image_size
  bytes a partir do Image; não impõe genericamente comprimento múltiplo de 2 MiB.
- `include/linux/cma.h:56–58` e `mm/cma.c:427–468`: count e align independentes.
- `kernel/dma/contiguous.c:408–451`: setup CMA do nó reserved-memory usa
  order_per_bit zero nesta fonte; não houve leitura desse campo privado runtime.
- `mm/page_alloc.c:8838–8906`: range ACR não precisa de alinhamento pageblock/
  MAX_ORDER; isolamento temporário é ampliado para limites maiores.

**768 KiB nominais não são folga operacional comprovada.** O isolamento interno
pode abranger uma faixa maior e afetar alocações concorrentes temporariamente.
Nem o sucesso 2 MiB nem esta aritmética provam disponibilidade do pedido grande.
Não usar ACR diretamente, emprestar pools dedicados ou desabilitar drivers.

A alternativa não foi adotada no layout/loader/modelos e não foi testada no
aparelho. Uma adoção precisaria rever tamanho/extensão por recurso, staging e
envelopes sem reetiquetar as fixtures existentes. O módulo pequeno usa sua
constante de tamanho também no mask de alinhamento porque 2 MiB é potência de
dois; um ensaio de 31,25 MiB **não pode** simplesmente trocar esse número:
deve separar length de base-alignment e rever código/parser/artefato.

## Próximo incremento e autorização

O próximo experimento que responde ao tamanho do Image pode ser um módulo
separado, de pedido fixo **8.000 páginas, align=9**, sem payload e com liberação
imediata. Isso seria 15,625 vezes o pedido já testado e ocuparia 97,65625% do
pool nominal; não é extensão automática da autorização de 2 MiB.

Antes de nova execução: escopo/tamanho explicitamente aprovados, fonte/testes/
build offline separados e inspecionados, novo intento e guards. Não houve
implementação, build ou carga desse módulo maior nesta etapa.

Suíte existente: 82 grupos; nenhuma nova contagem host por executar o teste real.
Evidência: `private-diagnostics/cma-small-runner-review-03/` e
`private-diagnostics/cma-small-live-03/`.
Sem novos comandos no aparelho depois do encerramento confirmado; sem commit/push.
Progresso global ~40% subjetivo, sem conversão deste marco em prontidão para boot.
