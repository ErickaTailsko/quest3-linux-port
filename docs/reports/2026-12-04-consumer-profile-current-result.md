# Perfil atual: release/config iguais, DT bruto diferente

A confirmação somente leitura autorizada concluiu no mesmo boot da coleta
de vínculos 02, com checkpoints próprios iguais antes/depois.

| Item | Resultado |
|---|---|
| Release | `5.10.246-gd7102a837402`, coincide |
| SHA-256 config.gz | `a8fc09c1b78fb07216b9dfaef2f91a8108780471aa8e157589924ac8042c6260`, coincide |
| SHA-256 DT bruto atual, leitura limitada | `521dfc227194c204caa2838349f92d653c064bce9aeea7c8e509aec3064d87d8`, diverge |
| Âncora DT revisada | `6585b88443fb974d60956d5db9801bd47b203e2bb77f1ed23afb4dc563d5515a` |
| Saída decodificada total | 355 bytes, limite 4.096 |
| Completions | 4 conhecidos, retorno zero |
| Comandos root | 3: boot-before, perfil guardado, boot-after guardado |
| Módulo / alocação / escrita / desligamento | Nenhum solicitado |

Os hashes foram calculados no aparelho com leitura de no máximo 1.048.577 bytes
por arquivo via head, sem transferir config ou DT bruto. O config coincide
exatamente com o gzip conhecido, menor que esse limite. Para o DT divergente,
sem tamanho/header atual observado, não se afirma que o hash represente
necessariamente o arquivo inteiro se ele exceder o limite. Em qualquer caso,
a âncora exata anterior não foi confirmada.

Não houve comando depois do boot-after. Nenhuma âncora de módulo, runner ou
admissão DT foi alterada. O guard deste intento está consumido e preservado.

## Consequência para os consumidores

Os vínculos observados na coleta 02 pertencem ao mesmo boot destes checkpoints.
Release e config iguais reforçam a correlação, mas não provam equivalência do
binário inteiro nem do DT atual. Não é possível atribuir o vínculo atual ao
linux,cma anteriormente revisado apenas com estes dados.

Não inferir que a diferença seja novamente só RPC/capabilities: isso ocorreu
em comparação anterior, não foi observado no DT atual. Tampouco são conhecidos
bitmap, maxchunk, posições ou titulares atuais das reservas CMA.

## Próximo passo possível, ainda não executado

Captura privada somente leitura do DT atual, limitada a 1 MiB, com checkpoints
iguais ao boot observado, seguida de validação local de header/tamanho e
comparação com a âncora revisada. Requer autorização própria; não é retry
automático deste intento. Se a captura atingir o limite ou for inconsistente,
parar sem escalada de tamanho.

Mesmo uma diferença restrita não autoriza automaticamente mudar a âncora de
admissão nem alocar. Se houver mudança de RAM/CMA/bindings, revisar antes de
qualquer inferência. Nenhum buffer de terceiros pode ser liberado.

Evidência privada: `private-diagnostics/cma-consumer-profile-01/`.
96 grupos host anteriores mantidos; nenhum teste novo por esta observação.
Sem payload, handoff, reset, commit ou push.
