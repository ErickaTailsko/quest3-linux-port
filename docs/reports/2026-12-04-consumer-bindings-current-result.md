# Vínculos atuais — DMA/IOMMU e minidump vinculados, reservas não medidas

**Coleta somente leitura concluída no boot atual**, conforme novo escopo
autorizado após a parada da coleta 01. Não foi exigida igualdade com o
boot antigo; checkpoints antes/depois são iguais dentro desta observação.

| Item | Observação |
|---|---|
| Saída total decodificada, incluindo enumeração/checkpoints | **430 bytes** |
| Limite autorizado | 16.384 bytes |
| qcom_dma_iommu | Diretório presente, **1 vínculo** de dispositivo |
| qcom-minidump | Diretório presente, **1 vínculo** de dispositivo |
| Boot antes/depois | Igual |
| Completions | 4 conhecidos, retorno zero |
| Comandos root | 3: boot-before, vínculos guardados, boot-after guardado |
| Módulo / alocação / escrita / desligamento | Nenhum solicitado |
| Comandos depois da coleta | Nenhum |

Os nomes dos devices correspondem ao nó DMA/IOMMU e ao nó mini_dump_mode
conhecidos. Links/raw frames e UUID permanecem privados.
É observação de vínculos no instante da coleta, **não prova contínua de
lifetime ou estado de todas as reservas**.

## O que passa a ser conhecido

Os dois candidatos não estão apenas declarados em fonte/DT: foram observados
vinculados a devices no boot atual.

Na fonte anteriormente revisada, o probe Qualcomm DMA/IOMMU exige sucesso
de seu pool atômico padrão 256 KiB antes de retornar sucesso, sem fallback
buddy nesse setup. Porém esta coleta **não releu release, config ou hash do DT
do boot atual**. Não afirmar como medição atual que esses 256 KiB estejam no
linux,cma de 32 MiB revisado anteriormente.

No minidump, mesmo na fonte revisada, o probe não prova sucesso dos pedidos
CMA de DMABUF_INFO/DMABUF_PROCS: seus retornos não são propagados como falha
do probe. O vínculo não mede os 512 KiB nominais nem prova sua retenção.

## O que continua desconhecido

- Reservas CMA ativas, titulares e posicionamento físico.
- Bitmap e maior janela disponível.
- Correspondência do kernel/config/DT atual ao perfil revisado.
- Atribuição retrospectiva de reservas à recusa do intento 05.

Nenhum fd foi varrido, buffer aberto/liberado ou driver desligado. Bind/unbind/
uevent e module foram explicitamente ignorados na listagem. Sem debugfs,
callbacks novos ou tracing.

## Próximo dado necessário antes de inferir o pool atual

Uma eventual próxima coleta somente leitura deve confirmar release e hashes
config/DT do **mesmo boot atual**, com checkpoints próprios. Se corresponderem
às âncoras revisadas, isso liga o vínculo observado ao caminho fonte/DT conhecido,
ainda sem medir ocupação ou maxchunk.

Essa confirmação não foi executada automaticamente após os vínculos. Exige
escopo próprio, sem carga, alocação, escrita ou desligamento. Se o DT divergir,
compará-lo antes de reancorar qualquer operação de módulo.

Mesmo confirmando perfil, as APIs públicas revisadas não expõem um snapshot
completo dos titulares do bitmap. Ler exporter/size DMA-BUF ou driver link
não garante encontrar a janela. Posse segura exige concessão pelo allocator.

Evidência: `private-diagnostics/cma-consumer-bindings-02/`. A coleta 01 e seu
guard permanecem encerrados/preservados. 96 grupos anteriores mantidos; nenhum
grupo novo por esta observação. Sem reset, payload, handoff, commit ou push.
