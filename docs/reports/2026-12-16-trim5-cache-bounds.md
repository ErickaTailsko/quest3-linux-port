# Trim5 — cobertura condicional dos três destinos

`python3 quest3/layout-review/trim5_cache_bounds.py` cruza o resumo público
da retenção com as dimensões do trim5. Cada intervalo começa em zero relativo
à própria extensão. Nenhuma consulta ao dispositivo ou operação de cache.

| Destino | Bytes preparados | Passos de 64 B | Bytes omitidos se arredondar apenas o arquivo a 64 B |
|---|---:|---:|---:|
| Image | 24.248.320 | 378.880 | 1.605.120 |
| initramfs | 598.016 | 9.344 | 2.944 |
| DT | 700.416 | 10.944 | 1.600 |

O cálculo inclui zeros até o tamanho efetivo da Image e as caudas de página.
Os 399.168 passos hipotéticos abrangem 25.546.752 bytes sem usar as 931 páginas
restantes. A diferença de 1.609.664 bytes é relativa à cobertura de passos de
64 bytes; o arredondamento dos arquivos já inclui 75 bytes de zeros.
Não houve omissão no ensaio de retenção, que usou as páginas completas.

Para efeitos que ocupem a linha naturalmente alinhada contendo cada ponto,
os tamanhos hipotéticos 64, 128, 256, 512, 1.024 e 2.048 dividem 4.096.
O último efeito termina no limite exclusivo da extensão. Sem alinhamento,
um intervalo de 128 bytes que comece 127 bytes antes do fim contém o último
ponto e excede a extensão em um byte. É um contraexemplo matemático, não
uma observação de comportamento do hardware.

O teste cobre os 256 pares de campos CWG de quatro bits, inclusive valores
reservados combinados com zero. Segue a [revisão de CWG](2026-11-27-cwg-sanitised-upper-bound-review.md).
CWG não foi medido. A amostra de DminLine não certifica o passo para outra
janela ou CPU. Mesmo um CWG válido limita tamanho, sem estabelecer sozinho
o alinhamento dos efeitos. Ainda faltam evidências do domínio de CPUs,
dos atributos e da continuidade dos mapeamentos, da última escrita e da
publicação até PoC. B0 permanece pendente.
