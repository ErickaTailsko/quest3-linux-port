# Trim5 — cópia dos três arquivos confirmada no Quest 3

O ensaio 01 concluiu as cinco passagens sobre 6.237 páginas. A Image,
o initramfs original e o DT ajustado às concessões passaram na releitura
SHA-256 pelo módulo. Total das fontes: 23.937.013 bytes; área verificada:
25.546.752 bytes, incluindo zeros. Tempo da transação no módulo:
708.848.664 ns. Erro zero, fase 4, pico 3, sem blocos ou referência residual.

A auditoria local conferiu a enumeração e 21 respostas remotas, incluindo
os pontos de controle do boot, a identidade do binário, o relatório,
a remoção normal e a limpeza. Guard consumido. Evidência privada:
`private-diagnostics/trim5-stage-live-01/`. Resumo: `runtime-verification.json`.

Os destinos foram zerados e devolvidos. Não houve execução da Image.
O resultado não valida retenção para a transição, publicação de cache
ou quiescência de DMA. Uma nova operação exige concessões próprias.

## Escopo da preparação

O ELF privado de 24.668.976 bytes contém a Image trim5, o initramfs original
e o DT USB2 preparado a partir da captura 06. `inputs.S` incorpora as três
fontes na seção de inicialização de dados somente leitura. O verificador
confere o tipo, limites, atributos e SHA-256 de cada símbolo e rejeita
relocações no conteúdo. O módulo contém DT privado: manter o binário e a
árvore de compilação em `private-diagnostics/trim5-stage-build-01/`.

Uma execução solicita concessões novas de 24+2+2 MiB. As cinco passagens são:

1. Conferir as fontes e calcular hashes esperados para os destinos. Preencher
   no buffer temporário do DT os campos de início e fim exclusivo do initrd
   a partir da concessão real. Nenhuma escrita nos destinos nesta passagem.
2. Conferir novamente e copiar as páginas preparadas, incluindo os zeros.
3. Reler os destinos pela CPU e verificar os três SHA-256 de staging.
4. Zerar explicitamente os destinos utilizados.
5. Reler e confirmar os zeros, revalidar metadados e devolver os blocos.

Cada passagem percorre 6.237 páginas (25.546.752 bytes). As outras 931
páginas não recebem cópias. O módulo não executa a Image, não publica
caches para transição e não altera drivers. As verificações de metadados
não demonstram exclusão de DMA ou de todos os escritores.

Uma falha na cópia ou na verificação congela o estado: podem restar
conteúdo parcial, até 28 MiB retidos e o módulo residente. A transferência
privada e o carregamento exigem espaço e memória adicionais. Perda de
confirmação interrompe todos os comandos, inclusive limpeza; pode restar
arquivo temporário no aparelho. O runner usa a captura 06 exata e guard
separado. Sem execução no Quest nesta preparação.

O build passou na verificação `joint=True, stage=True` com 38 símbolos
versionados e cinco unidades C protegidas. Quatro adulterações de entradas
no ELF foram recusadas. `test-stage.py --real` usa os dados reais em arrays
locais, simula nove falhas e compara a saída com uma reconstrução independente.
`test-integration.py` verifica nove relatórios do invólucro C com decisões
de staging simuladas. `test-runner.py` usa apenas transporte simulado.
