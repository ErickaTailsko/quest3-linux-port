# Ensaio CMA pequeno — especificação para implementação e aprovação

**Plano preparado; não implementado, construído ou executado.**
Objetivo: observar uma aquisição real de 2 MiB no CMA padrão e a devolução pelo
par tipado correto, sem escrever/ler payload, staging, manutenção de cache ou
handoff. Isso é um experimento de allocator, não o candidato cache-leaf B0.

Base reutilizada: [inventário e baseline](2026-11-27-existing-captures-and-adb-baseline.md),
[decisão de rota](2026-11-17-stock-allocation-decision.md),
`quest3/restart-backend-design/stock-allocation-source-review.json`,
consulta de identidade e build existentes. Nenhuma nova coleta ADB nesta etapa.

## 1. Pedido fixo proposto

| Campo | Valor / limite |
|---|---|
| Pool | Somente default CMA cuja identidade corresponda a `/reserved-memory/linux,cma`, nome e descritor esperado de 32 MiB |
| Tamanho | **2.097.152 bytes = 512 páginas de 4 KiB** |
| Alinhamento | Ordem **9 em páginas**, isto é, 2 MiB; não passar 2.097.152 como argumento align |
| Número de chamadas | No máximo **uma chamada externa a cma_alloc**; nenhum retry externo |
| GFP proposto para revisão do fonte | GFP_KERNEL com __GFP_NORETRY e __GFP_NOWARN; sem __GFP_ZERO, __GFP_NOFAIL ou prioridade forçada |
| Conteúdo | Nenhum readback, checksum, pattern, zero-fill ou acesso ao conteúdo pelo módulo do ensaio |
| Retenção | Somente entre retorno da aquisição, validação de metadados/endereço e chamada imediata de release; sem sleep artificial |
| Devolução | Uma chamada cma_release com os mesmos area, page e count originais, somente se houve aquisição |
| Buddy/initrd/DT | Fora deste primeiro ensaio |
| Escalonamento | Nenhum aumento automático para 4/16/32 MiB após sucesso ou falha |

2 MiB correspondem a 1/16 da capacidade nominal considerada. Isso limita o
pedido de payload, **não** todo consumo de metadados, memória migrada/reclaimed,
tempo ou impacto. CmaFree global 528 KiB não prediz o resultado específico.
Nenhum endereço fixo do Quest Pro ou do iomem histórico é usado como destino.

## 2. Contrato de fonte a respeitar

Na árvore `.work/kernel/` revisão
`dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`:

- `include/linux/cma.h:56–58`: quarto argumento de cma_alloc é **gfp_t**, não
  bool no_warn; retorno é page ou NULL. cma_release retorna bool.
- `mm/cma.c:437–589`: coordena bitmap e chama ACR vendor internamente.
  Não chamar ACR diretamente nem ler bitmap/campos privados do pool.
- `mm/cma.c:473–553`: pode bloquear em mutex, migrar/reclaim e procurar outros
  candidatos. NORETRY evita certos ciclos de espera, não toda busca interna.
- `mm/cma.c:601–623`: release usa page/count fornecidos; count errado pode
  chegar a VM_BUG_ON. Guardar os originais, não reconstruí-los de PA/relatório.
- `mm/cma.c:48,106–219`: armazenamento/ativação do pool de boot sustentam o
  racional fonte, não provam equivalência completa do binário ou todos os
  caminhos concorrentes de hot-remove/mem_buf.

A consulta existente `quest3/cma-identity-query/q3_cma_identity.c` não aloca.
Seu .ko/verificador/allowlist não podem ser reutilizados sob alegação de conter
este ensaio. Uma implementação futura será módulo separado, com nome/esquema/
hash/imports próprios, sem alterar o controlador atual desarmado.

Preservar CFI estrito, SCS, Full LTO, MODVERSIONS, PAC/BTI e demais proteções
stock revisadas. Imports/CRCs conhecidos: cma_alloc 0x8b349932 e cma_release
0x43abe439, GPL vmlinux; isso não aprova por si só ABI/lifetime runtime.

## 3. Ordem única proposta, ainda não executável

1. **Antes da implantação:** revisar fontes e artefato separados, flags/imports,
   identidade/procedência do pool, cenários negativos e supervisão concreta.
   Diretórios novos exclusivos; preservar consulta/loader/candidatos existentes.
2. **Antes da carga autorizada:** confirmar boot/kernel/config aplicáveis e root
   efetivamente disponível por mecanismo aprovado. A última coleta foi shell,
   não uma autorização de `su`/`adb root`. Reusar arquivos estruturais, checando
   apenas as âncoras atuais exigidas pelo intento; não repetir inventário inteiro.
3. Registrar intenção durável com nonce, hash do .ko e escopo fixo; ausência
   prévia do módulo/endpoints e terminal de completion ligado à operação.
4. Na operação futura: validar token/opt-in e plataforma, criar infraestrutura
   de relatório e retenção antes de qualquer aquisição. Identificar pool
   mediante APIs públicas revisadas; igualdade reobservada não é lifetime pin.
5. Recusar antes de efeitos se identidade/contexto/retentores falharem.
   Se apto, chamar cma_alloc uma única vez com o pedido fixo.
6. Se NULL: registrar falha conhecida sem alegar errno detalhado que a API não
   fornece; não chamar release, ampliar tamanho/pool ou tentar de novo.
7. Se page: guardar tripla original, registrar duração e verificar bounds/
   alinhamento da faixa retornada. Erro nessa validação **não elimina o dever
   de devolver a alocação original pelo par correto**.
8. Chamar release uma vez; registrar retorno, duração e encerramento da posse
   declarada. Finalizar relatório imutável. Sua leitura não repete allocator.
9. Somente com conclusão inequívoca, boot consistente, relatório do intento e
   nenhuma posse residual pode ser considerada remoção do módulo do ensaio.
   Limpeza de arquivo transferido também precisa de posse/conclusão conhecida.

Sem sysfs write/ioctl para disparar outra alocação; sem parâmetros de tamanho,
PA arbitrário ou modo execute. Nenhuma chamada a shutdown, GPU, SCM, watchdog,
QMP/RPMh, hotplug, DMA sync, remap, memória física ou driver de dispositivo.

## 4. Estados de erro que a implementação precisa resolver

| Evento | Resultado exigido |
|---|---|
| Identidade inválida / infraestrutura insuficiente antes da aquisição | Recusa com zero chamadas CMA |
| cma_alloc retorna NULL | Falha conhecida, zero releases e zero retries externos |
| Page adquirida, validação de metadados falha | Uma devolução pelo handle original; resultado não aprovado |
| cma_release retorna false | Posse residual/erro; nunca retry cego, free por outra API ou unload automático |
| Falha de relatório depois da aquisição | Preservar estado original; não esconder posse ou falha de release |
| Timeout/interrupção/ACK perdido/journal falho | Estado host UNKNOWN, congelar novas ações inclusive reads/cleanup |

**Requisito obrigatório antes de build:** todos os objetos/ponteiros para posse
residual ficam em memória core retida, não module-init. Um caminho que retorna
erro de init após adquirir sem devolver perderia o estado quando o loader
desfaz o módulo. Também não basta exit void “recusar” rmmod.
A proposta precisa demonstrar retenção/refcount que impeça unload normal
enquanto houver posse não encerrada; force-unload fica proibido.
Essa lógica ainda não foi implementada ou validada.

A liberação já prevista no mesmo comando remoto pode continuar se o transporte
cair; isso não autoriza o controlador a emitir outra liberação. Não confundir
o processamento da operação iniciada com novo comando de cleanup.

## 5. Duração e evidência mínima

Não existe prazo duro provado para cma_alloc/cma_release. Não prometer “libera
em 30 s” nem usar watchdog/reset como timeout. Registrar relógio monotônico
antes/depois das APIs. Um limite host de observação pode ser escolhido na revisão
de execução, mas seu vencimento implica UNKNOWN, não cancelamento remoto.
Se duração estritamente limitada for requisito, este plano ainda não o atende.

Relatório mínimo: schema/nonce/hash/boot vinculados na evidência; parâmetros
fixos; identidade e erro/estágio; chamadas externas alloc/release 0 ou 1;
aquisição observada; page/area originais guardados internamente; faixa/align
validados; tempos; release solicitado/retornado/true; posse residual; conclusão.
Ponteiros crus não precisam ser publicados; PA, se registrado, é privado e
não vira endereço aprovado de boot. Ausência de warning não é prova de saúde.

Resultado positivo estreito: alocação de 2 MiB retornou, metadados conferiram e
release retornou true no intento ligado. **Não prova** disponibilidade de
32 MiB, retenção prolongada, isolamento DMA, integridade/cache, entrada ou boot.

## 6. Próxima autorização, com escopos separados

- **Agora concluído:** preparar este plano com fontes/capturas existentes.
- **Próxima unidade proposta:** implementar fontes do módulo separado e controles
  negativos host para esse fluxo. Não inclui ARM64/Kbuild nem implantação.
- **Build offline posterior:** toolchain/preparação stock novas e isoladas,
  inspeção de artefato/flags/imports; depende de escopo aprovado.
- **Execução posterior:** novo consentimento para artefato exato, transporte/
  privilégio revisados, uma tentativa 2 MiB e limpeza condicionada. Sem 32 MiB,
  buddy, staging, shutdown ou handoff.

Não são exigidos novos modelos de cache ou serviço distribuído como substituto
de um runner local revisado; o runner real e a política de completion continuam
necessários e ausentes. Nenhum desses próximos escopos foi executado.

Última suíte existente: 79 grupos; nenhum grupo/modelo novo nesta preparação.
B0 do cache-leaf PENDING; ~40% subjetivo, sem aumento por escrever o plano.
Evidência: `private-diagnostics/cma-small-allocation-experiment-plan-01/`.
Sem nova ADB, fonte candidata, build, módulo carregado, commit ou push.
