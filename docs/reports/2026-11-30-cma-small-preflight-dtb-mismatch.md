# Segundo preflight CMA — root/config conferem; DT diverge

**O aparelho foi encontrado, mas o ensaio não chegou à transferência/carga.**
Novo intento após o pedido de continuar, sem retomar ou apagar o intento 01.
Módulo/runner exatos foram reconferidos offline antes de qualquer chamada ADB.

## Evidência observada

| Checagem | Resultado |
|---|---|
| Enumeração | Um único aparelho selecionado, estado device |
| Root existente | uid=0, contexto Magisk, via su -c; sem adb root ou instalação |
| Boot ID | Obtido e usado como guard das leituras seguintes |
| Kernel release | `5.10.246-gd7102a837402`, corresponde |
| SHA de `/proc/config.gz` | `a8fc09c1b78fb07216b9dfaef2f91a8108780471aa8e157589924ac8042c6260`, corresponde |
| SHA de `/sys/firmware/fdt` | **`94146e12b63c956f21c66601eac354044702d0d520e25d93f693e6088ea64741`**, diverge |
| DT esperado | `7b377234c27f8c4c0d3ba8f48a1502e5aaff5f85ec476d8e90dc4ca22aca5077` |
| Chamadas concluídas | Seis passos, todos com completion conhecido |
| Transferência/mkdir remoto | Não iniciados |
| Inserções/remoções | **0 / 0** |
| Aquisição/liberação CMA | Não executadas |

O último passo foi `anchor-fdt`. O runner encerrou com
`runtime config/DT anchor mismatch` e congelou comandos seguintes.
Nenhum read de reconciliação, cleanup, retry ou reset foi enviado.
Os registros/guards dos intentos 01 e 02 ficam preservados.

## Reuso de dados antes de nova coleta

Foram examinados 18 arquivos FDT locais nas raízes de capturas, diagnóstico e
artefatos relevantes; nenhum possui o hash atual. Busca delimitada por nomes/
magic de DTB, sem abrir conteúdo de arquivos compactados nem árvores de inputs.
Inventário exato em `private-diagnostics/cma-small-live-02/local-dtb-search.json`.
O hash sozinho não permite descobrir qual propriedade mudou.

A diferença pode incluir dados variáveis entre boots, mas isso é hipótese,
não evidência de que RAM, reserved-memory ou recursos de plataforma são iguais.
Não substituir a constante esperada, ignorar `/chosen` globalmente ou desligar
a verificação apenas para passar no preflight.

## Próximo passo necessário

Captura diagnóstica separada e limitada do DT atual, somente leitura, com boot
verificado antes/depois e arquivo bruto privado. Comparar estrutura/propriedades
com o DT já preservado, especialmente identidade, memória, linux,cma, reservas
e configuração relevante ao ensaio. Não publicar seeds, serial ou boot UUID.

Somente se a diferença for compreendida e as premissas do ensaio permanecerem
válidas considerar nova âncora exata e novo intento revisado; não retomar o
journal parado. Diferença estrutural relevante exige parar para reavaliação.
Nenhuma captura adicional foi feita automaticamente neste intento.

Evidências: `private-diagnostics/cma-small-runner-review-02/` e
`private-diagnostics/cma-small-live-02/`.
Suíte existente: 82 grupos; .ko e código do runner inalterados, sem rebuild,
boot alternativo, commit ou push. B0 do leaf PENDING, ~40% subjetivo.
