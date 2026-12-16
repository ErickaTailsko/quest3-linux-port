# Trim4 concluído — Image de 26,75 MiB, sem remover recursos

**Build concluído com retorno zero; verificador estrito aprovado.** A mudança
-O2→-Os reduziu image_size em **4,5 MiB**, de 31,25 para **26,75 MiB**.
Nenhum novo comando no Quest, ensaio CMA, payload ou boot foi executado.

| Medida | Resultado |
|---|---|
| Release | `5.10.246-gd7102a837402-q3-usb-trim4-size` |
| Arquivo Image | 26.444.288 bytes |
| image_size ARM64 | **28.049.408 bytes / 26,75 MiB** |
| text_offset / flags | 0 / 0xa (LE, 4 KiB, placement flag) |
| Redução desde trim3 | 4.718.592 bytes / 4,5 MiB |
| Pedido pelo perfil vigente, arredondado a 2 MiB | **28 MiB / 7.168 páginas** |
| Capacidade nominal fora desse pedido no pool de 32 MiB | 4 MiB, não disponibilidade medida |
| Image SHA-256 | `05fdc8f56f51aa8a239ba31cab53db8b94d8dd80b4583de13162dfeaeed2da04` |
| Config SHA-256 | `74e65593f54c827c750a1a4a21b1a1a734be5a0994f795eeead9fa0cf22498ac` |

## Recursos e proteções

O delta completo de configuração é somente CC_OPTIMIZE_FOR_PERFORMANCE y→n
e CC_OPTIMIZE_FOR_SIZE n→y. Portanto não houve cortes adicionais de drivers,
USB ECM, RAM filesystems, BusyBox/initrd, pstore, diagnósticos ou proteções.
Não foi removido DWARF do host para simular economia no alvo.

CFI estrito, SCS, Full LTO, MODVERSIONS, PAC/BTI, KASLR, SELinux, seccomp,
usercopy, stack protector e RWX estrito permanecem configurados.
Nove comandos de unidades QMP/AOSS/SCM/DWC3/ECM/ramoops foram conferidos com
-Os e flags revisadas. Isso não é prova de todas as instruções/erratas ou de
dependências runtime. Desempenho com -Os não foi validado.

O primeiro verificador trim4 recusou indevidamente duas flags já presentes em
trim3: `-fno-sanitize-cfi-canonical-jump-tables` e `-fno-sanitize-blacklist`.
As grafias exatas foram confrontadas nos nove comandos anteriores/novos e no
Makefile:1008–1009. São parte do modo Kbuild CFI cross-DSO, não
`-fno-sanitize=cfi`. O checker foi corrigido apenas para essas duas grafias;
negativos continuam recusando desligar CFI/all, flags com sufixos e overrides.
Nenhum flag do candidato foi alterado para passar.

## Build e registros

Fonte, toolchain e preparação estão no
[registro de preparação](2026-11-30-usb-trim4-preparation.md).
Saída separada, semeada por cópia de trim3; build incremental, não frio nem
prova de reprodutibilidade. Alvo Image somente, sem conjunto completo de módulos
ou garantia de ABI com módulos stock.

Primeira invocação interrompida pelo timeout da ferramenta, registro 01
preservado. A continuação 02 terminou com retorno zero. O log 01 preserva
warning host modpost de const. O log 02 contém duas mensagens Git `fatal`
sobre `dbc2bc83a~..HEAD` no histórico raso, também vistas em builds anteriores;
não foram ocultadas. Não houve diagnóstico `warning:`/`error:` do compilador
nesse log 02; isso não torna a sequência inteira warning-free.

## Consequência para a memória — somente geometria

O perfil host vigente já arredonda image_size para múltiplos de 2 MiB.
Com este Image, o pedido seria 28 MiB, sem mudar essa política para comprimento
de 26,75 MiB. Não é necessário adotar a alternativa page-rounded para obter
uma redução do pedido.

No modelo de pool vazio de 32 MiB e base alinhada, 28 MiB admitem três posições
relativas: 0, 2 e 4 MiB. Isso melhora a geometria em relação à janela única
do ensaio de 31,25 MiB, **mas não revela bitmap, páginas pinned, capacidade
atual ou sucesso de migração/isolamento**. O NULL anterior não foi diagnosticado.

Com slots separados de 2 MiB para initrd e DT, a soma nominal seria 32 MiB.
Esses slots continuam previstos em alocações buddy separadas: a soma não
autoriza colocá-los no CMA, pedir uma janela única ou tratar todo o pool como livre.
Nenhuma base foi selecionada, nenhum destino foi adquirido/retido.

O DT USB2 privado foi gerado da captura atual com sete mudanças revisadas,
mantendo demais valores/reservas/capabilities. O initramfs existente passou
rechecagem CPIO/ELF/QEMU userspace. Nenhum desses testes demonstra novo kernel
no init, enumeração ECM ou retenção física de logs.

## Próximo limite operacional

Um ensaio de capacidade **28 MiB/7.168 páginas, align=9**, sem payload e release
imediato, seria um intento novo com artefato e autorização próprios. Não reutilizar
os guards consumidos, parametrizar arbitrariamente o módulo anterior ou aumentar
retries. A presente redução/build offline não executa esse ensaio.

Ainda faltam destinos reais, lifetime, staging, publicação de cache, shutdown
CPU/device/DMA/SMMU, watchdog/QMP, entrada ARM64 e logs recuperáveis. B0 permanece
PENDING. Não há prontidão para boot, flash ou handoff.

Suíte: **87 grupos aprovados**, zero falhas/ignorados; geometria medida coberta
no grupo novo trim4. Artefatos/resultados em `quest3/usb-trim/trim4-*`;
evidência privada em `private-diagnostics/usb-trim4-build-01/`,
`usb-trim4-build-02/` e `usb-trim4-payload-host-01/`.
Sem commit/push; candidatos e intentos anteriores preservados.
