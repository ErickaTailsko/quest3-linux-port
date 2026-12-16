# Trim5 — cópia e releitura no host

`python3 quest3/trim5-staging/test-stage.py` usa dados artificiais.
Com `--real`, exige a Image, o initramfs original e o DT USB2 privado
da captura 06, todos com tamanho e SHA-256 fixados. A execução não usa ADB.
Os endereços do provedor simulado são números de teste, nunca ponteiros.

| Entrada | Arquivo | Área verificada | Zeros |
|---|---:|---:|---:|
| Image | 22.643.200 | 24.248.320 | 1.605.120 |
| Initramfs | 595.037 | 598.016 | 2.979 |
| DT preparado | 698.776 | 700.416 | 1.640 |

Diferença importante frente ao ensaio conjunto: o DT USB2 inicial tinha
698.940 bytes. `prepare-bootargs.py` altera somente os argumentos e reduz
o arquivo em 164 bytes. O descritor do teste local é recalculado antes de
copiar. Em `/chosen`, os dois campos de oito bytes recebem o início e o fim
exclusivo do arquivo initramfs, sem arredondar o fim. A comparação semântica
inclui reservas e CPU. O perfil real foi conferido também por roundtrip `dtc`.

O teste compila o núcleo conjunto com provedores simulados. Em estado
`JOINT_HELD`, o C copia em páginas de 4 KiB para três arrays locais,
relê os bytes, confere os zeros e verifica sentinelas até o fim das
capacidades. Só então emite a cópia e devolve os blocos simulados em ordem
inversa. Python compara os arquivos e seus hashes e verifica os zeros.
Casos negativos: corrupção de arquivo, zeros e sentinela, estado incorreto,
fonte truncada ou excedente e troca de pool. A referência integral em memória
é exclusiva deste teste, não um requisito adicional de RAM no aparelho.

Evidência em `private-diagnostics/trim5-stage-host-01/`. Para um teste no
aparelho ainda é preciso validar os mapeamentos graváveis e a exclusão de
outros escritores, manter fontes estáveis, vincular o DT às novas concessões
e conferir a releitura antes de devolver os handles. O módulo anterior não
possui interface de escrita. Nenhuma aprovação de gravação ou boot implícita.
