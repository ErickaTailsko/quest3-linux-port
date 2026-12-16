# Trim5 — geometria conjunta confirmada no Quest

Após reinício pelo usuário, boot novo confirmado. Captura 06: 47 etapas,
31 bytes diferentes da 05, somente `reg` e endereço de unidade do RPC.
DT USB2 regenerado com sete alterações, 698.940 bytes. O runner 02 da
referência anterior não foi usado. O 03 exige a comparação fixada por SHA
e o hash exato do DT bruto. A repetição solicitada terminou com `fit=1`,
fase 4, pico 3, erro zero, sem blocos retidos ou referência residual.
Tempo do módulo 25.488.804 ns. Conferidas a enumeração e 21 respostas
remotas, a remoção normal e a limpeza desta tentativa. Guard 03 consumido.
A limpeza do envio 01 permanece desconhecida. Evidência privada em
`private-diagnostics/trim5-joint-live-03/`.

Nenhum payload foi gravado. A geometria observada não reserva endereços
para reutilização, não prova a publicação de cache nem autoriza o handoff.

**Intento 01 posterior à preparação:** autorizado e consumido. Interrupção
durante o envio, antes da inserção. Sem resultado de alocação conjunta.
Não repetir nem presumir que a operação remota terminou. Ver `docs/STATUS.md`.

Uma transação durante a inicialização de `q3_joint_trial`: 6.144 páginas
do CMA padrão (alinhamento de ordem 9), depois dois blocos buddy de ordem
9. São 28 MiB no total, sem exigir que os três blocos sejam adjacentes.
O núcleo mantém os três handles enquanto confere limites, alinhamento,
ausência de sobreposição e janela Image/initrd. O DT USB2 da captura 05
é uma referência de tamanho, não o DT final com bootargs e initrd.

`fit=1` só indica que a geometria passou. Sucesso completo exige também
fase 4, pico 3, erro zero e nenhum handle ou referência residual.
Devolução inversa: DT, initrd, Image. `__free_pages` não retorna status.
Falha de `cma_release` ou inconsistência de posse interrompe a operação.
Em fase 6 ou com conclusão incerta, não remover nem tentar de novo.

Verificação: `tools/verify-buddy-trial-module.py`, função `verify` com
`joint=True`, diretório deste ensaio como core e trial. Build em
`.work/trim5-joint-src-02/trim5-joint-fit` e `.work/trim5-joint-stock-02`.
32 versões conferidas, incluindo `module_layout`. Os dois pedidos buddy
aparecem como dois locais de chamada após Full LTO. A liberação no sucesso
foi integrada ao init, que chama `unwind` diretamente.

112 grupos host passaram, inclusive oito relatórios do C com provedores
simulados, teste UBSan do núcleo e falhas de transporte. Evidências locais:
`private-diagnostics/trim5-joint-fit-01/`. Sem autorização de execução
nesta preparação. O ensaio não grava payload nem retém RAM após sucesso.
