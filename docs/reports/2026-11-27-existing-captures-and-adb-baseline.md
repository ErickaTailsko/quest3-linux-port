# Reuso das capturas e coleta básica ADB autorizada

## Resultado prático

**As capturas locais já permitem continuar a comparação e o desenho offline
do próximo ensaio. Não é necessário repetir coleta genérica de DT/config.**
Nenhum ensaio de aquisição de RAM ou handoff foi executado.

Após autorização específica, foi feita uma coleta única de interfaces existentes:
enumeração ADB, id, uname, fingerprint do build, meminfo, iomem, modules,
model/compatible do DT e boot ID antes/depois das leituras.
Sem adb root, su, scripts enviados, push, módulo, escrita solicitada ao aparelho,
memória física, allocator, reset ou salto. Boot ID permaneceu igual nos
checkpoints observados, não constituindo observação contínua.
O pedido posterior de conferir arquivos prévios foi atendido sem novas consultas
ao dispositivo. Esta autorização de coleta foi utilizada; não permite repetição.

## Comparação com material já disponível

| Informação | Já disponível / observação atual | Ação |
|---|---|---|
| Kernel | Release anterior e atual `5.10.246-gd7102a837402` | Reutilizar âncoras; igualdade de release não prova igualdade binária/config |
| Identificação DT | Compatibles iguais à captura de mapas anterior; model atual Eureka (PVT1.0) | Reutilizar DT completo histórico para revisão, sem alegar igualdade byte a byte do DT inteiro atual |
| Módulos | 271 nomes antes e agora, sem nomes adicionados/removidos | Inventário disponível; não prova mesmos hashes, refs ou estado interno |
| Config | `device-config.gz` anterior preservado | Não extraído novamente; compatibilidade efetiva futura precisa revisão própria |
| Memória física | iomem anterior com endereços disponível | Atual veio com endereços zerados e não o substitui |
| Geometria de memória | zoneinfo/pagetypeinfo anteriores disponíveis | Reutilizar para análise estrutural, não disponibilidade atual |
| Privilégio | Captura anterior via contexto root; coleta atual uid=2000(shell) | Sem elevação nesta coleta; isso não demonstra que root via outro mecanismo deixou de existir |
| Memória dinâmica | Atual CmaTotal=405504 KiB, CmaFree=528 KiB; MemAvailable=3102144 KiB | Contadores globais momentâneos, não identidade/capacidade livre de um pool específico |

Raízes históricas principais:

- `private-diagnostics/2026-11-16/eris-quest3-live-20261116-02/`
- `private-diagnostics/memory-maps-20261117T101933Z/`
- `private-diagnostics/pmsg-same-boot-01/`
- `quest3/device-review/platform-review.json`
- `quest3/usb-trim/trim3-allocation-assessment.json`

A busca delimitada por CmaTotal/CmaFree em txt/json/log menores que 2 MB nas
capturas/uploads examinados não encontrou snapshot anterior desses contadores.
Não é alegação de ausência em todo arquivo binário, compactado ou outra pasta.
Hashes/caminhos e escopo estão em `prior-capture-comparison.json` da evidência.

## O que realmente falta, e não se obtém com mais cat genérico

O trim3 requer 32 MiB contíguos, toda a capacidade nominal de 32 MiB do CMA
considerado. CmaTotal global não aumenta esse pool para 396 MiB; CmaFree global
não informa seus bits de alocação. MemAvailable não é capacidade contígua.
Migração/reclaim podem afetar um futuro resultado de alocação; 528 KiB agora
não prova impossibilidade permanente nem autoriza descarregar drivers.

Próximo marco funcional a preparar: **ensaio delimitado de aquisição/retenção/
liberação, sem payload, staging, manutenção de cache ou salto**. Identidade do
pool, política de tamanho/impacto, pares de liberação, limite de duração,
supervisão e comportamento em incerteza precisam formar escopo específico.
A consulta de identidade já existente não aloca RAM e não deve ser descrita
como se esse ensaio já estivesse implementado.

Não alterar o controlador desarmado ou integrar o loader sob autorização de
leitura. Fontes/build de experimento e sua execução exigem autorização própria.
O guia Quest Pro também exige rever RAM/SoC/DT específicos; sua janela fixa
não substitui aquisição no Quest 3.

Evidência privada: `private-diagnostics/adb-basic-readonly-01/`.
Nenhum código/modelo alterado, nenhum novo teste; última suíte preservada:
79 grupos aprovados. B0 PENDING, ~40% subjetivo; sem commit/push.
