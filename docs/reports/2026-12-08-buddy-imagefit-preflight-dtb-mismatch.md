# Ensaio buddy 01: interrompido no DT, antes de transferir/carregar

## Resultado real

O usuário autorizou o ensaio único proposto. A execução passou por enumeração,
root existente, boot-before, release e config, mas **recusou o DT bruto atual**.
O runner encerrou o intento antes de criar diretório remoto, transferir arquivo
ou carregar módulo. Nenhum comando posterior foi enviado ao Quest.

| Item | Resultado |
|---|---|
| Completions | 6 conhecidos, todos retorno zero |
| Comandos root | 5, somente leitura/preflight |
| Release | 5.10.246-gd7102a837402, coincide |
| SHA config.gz | `a8fc09c1b78fb07216b9dfaef2f91a8108780471aa8e157589924ac8042c6260`, coincide |
| SHA DT esperado | `521dfc227194c204caa2838349f92d653c064bce9aeea7c8e509aec3064d87d8` |
| SHA DT observado | `e0974cc9231a10836836d6cbe4e32cbb822314f510da7f95c3eccbee120e937b` |
| Boot-before | Diferente do boot da última captura DT |
| Checkpoint final de boot | Não solicitado após a parada |
| Transferências / inserções / remoções de módulo | 0 / 0 / 0 |
| Chamadas de alocação neste intento | Nenhuma |
| RAM retida / payload / handoff | Nenhum |

Não houve timeout ou conclusão remota desconhecida. Houve **recusa de âncora
com conclusão conhecida**; mesmo assim a política do runner congela todas as
ações posteriores. O guard 01 foi consumido e deve continuar preservado.
Não retomar nem reutilizar esse guard sob outro diretório.

O resultado não diz se sete blocos buddy poderiam formar a janela: o allocator
sequer foi chamado. Não classificar como ENOMEM, gap ou falha do novo módulo.

## Reutilização de evidência local

Antes de propor nova extração, foram examinados 26 blobs .dtb existentes
(21 hashes distintos, todos até 2 MiB) em private-diagnostics e quest3.
Nenhum coincide com o novo hash observado. Também não apareceu esse hash
na busca de JSONs privados existentes antes de registrar este resultado.

Essa busca não prova ausência em qualquer arquivo possível: não varreu
automaticamente todo stdout enquadrado, downloads externos ou outros volumes.
Se o usuário já tiver o blob exato, ele pode ser comparado offline.

Não presumir que a mudança seja apenas RPC/capabilities por ter sido assim
nas comparações anteriores. RAM/CMA e bindings deste DT atual ainda não foram
comparados. Não relaxar a verificação, normalizar ou substituir o hash do runner.

## Próximo escopo proposto, não executado

Captura privada somente leitura do DT atual, até **1 MiB**, com boot-before
igual ao observado e boot-after igual, sem escalada de tamanho ou retry.
Validar header/tamanho/hash localmente e comparar todas as propriedades e
reservas antes de preparar qualquer novo intento.

Nova captura não autoriza automaticamente mudar a âncora nem repetir a carga.
O módulo/runner exatos e os intentos anteriores permanecem preservados.
Sem nova concessão de RAM, BusyBox ainda não executou no novo kernel do Quest.

Evidência: `private-diagnostics/buddy-imagefit-live-01/`.
Suíte anterior mantida em 101 grupos, zero falhas/skips; nenhum grupo novo
ou novo teste de allocator por este preflight. Sem commit/push ou driver shutdown.
