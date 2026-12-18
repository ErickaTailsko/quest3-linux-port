# Console anterior via ADB sem root

## Tentativa 04 — consulta confirmada no novo boot

A tentativa 03 terminou na seleção local do dispositivo (`device not found`),
antes do shell. Após confirmação da conexão e nova autorização, a tentativa
04 usou guard próprio. A referência inicial coincidiu com a verificação
pós-02. Quatro conclusões conferidas: referência (0,046 s), espera pela
desconexão (26,837 s), espera pela reconexão (16,326 s) e consulta (0,114 s).
São tempos do host; não medem a duração da inicialização do kernel.

O identificador mudou e permaneceu estável durante a consulta. Entre 9,80 e
9,86 s de uptime, o pstore estava montado. `stat` em `console-ramoops-0`
retornou arquivo não encontrado; a listagem posterior retornou permissão
negada. A abertura foi omitida, sem bytes do console. `sys.boot_completed`
não informou valor. Não ficou provado que a consulta antecedeu os consumidores,
que o diretório estava vazio ou que o firmware perdeu o registro.

Guard consumido. Evidência privada: `trim5-next-console-04`. A mesma combinação
de respostas já apareceu em outro boot aos 929,53 s. Repetir o mesmo
procedimento não distingue as causas; priorizar evidência independente.

## Protocolo 03 — preparação

O modo `--consent-extended-console` reutiliza o diagnóstico de visibilidade
do protocolo 02, com guard e diretório próprios (`trim5-next-console-03`).
Antes de sinalizar prontidão, confere as evidências do timeout local e da
consulta posterior. A referência lida no aparelho precisa coincidir com o
boot dessa consulta. Se mudou, parar e revisar a nova situação.

| Fase | Limite | Operação |
|---|---:|---|
| Referência | 15 s | Shell sem root, antes da confirmação de prontidão |
| Desconexão | 300 s | Espera local do ADB |
| Reconexão | 180 s | Espera local do ADB para o mesmo serial |
| Consulta | 15 s | Uma chamada de shell com validação de mudança de boot |

O diário registra fase, uso de shell remoto e tempos relativos monotônicos.
Um timeout em qualquer fase encerra o ensaio. Não há reinício automático,
repetição ou retomada. A volta do ADB não garante boot novo nem disponibilidade
do pstore. A identidade do boot é conferida antes do acesso ao console.

Teste local: atraso sintético de 138 s até a desconexão e 10 s até o retorno,
sem espera real. Não se trata de medição da queda USB da tentativa anterior.
Foram simulados também timeout nas quatro fases, referência desatualizada,
reconexão no mesmo boot, respostas inválidas e reprodução dos três logs QEMU.

## Tentativa 02 — espera expirada e mudança de boot confirmada depois

A referência inicial foi confirmada. O processo local `wait-for-disconnect`
atingiu o limite de 120 s sem confirmar a desconexão. A etapa de captura
não iniciou. O guard 02 permanece consumido e o diário original preservado
como interrompido. Não havia comando remoto pendente nessa espera.

Uma verificação separada e autorizada, sem root, confirmou identificador
diferente da referência e estável durante a consulta, uptime de 52,24 s
e `sys.boot_completed=1`. Subtraindo o uptime dos horários locais de início
e fim da consulta, o início estimado do kernel ficou cerca de 18 s após
o timeout, supondo relógio do host estável. Isso não data a queda do USB,
o pedido de reinicialização ou a disponibilidade do ADB. Não houve leitura
de pstore e nada se conclui sobre retenção. Evidências privadas:
`trim5-next-console-02` e `trim5-boot-recheck-01`.

## Protocolo 02 — verificação parcial no Android

Aos 929,53–929,61 s do mesmo boot da coleta 01, uma consulta independente
como `shell` confirmou `sys.boot_completed=1` e o pstore montado. A consulta
ao caminho exato por `stat` resultou em `not_found`. A listagem com `ls -1A`
resultou em `denied`. São operações distintas. Não concluir que o diretório
estava vazio, que o console foi removido ou que o acesso seria igual aos
9,47 s. O modo 0750 observado antes não identifica a causa da recusa.

Não houve abertura do console. Uma função de teste gerou 12 bytes conhecidos
no shell com entrada de `/dev/null`, exercitando o redirecionamento de saída
e a codificação base64. O host confirmou os bytes exatos. Isso não testa
`stat` no descritor de um registro aberto nem sua leitura. A consulta
consumiu seu próprio guard, preservado em `private-diagnostics/` junto à
evidência `trim5-visibility-check-01`. Essa verificação precedeu a tentativa 02.

`console_visibility.py` separa a consulta ao caminho (`lookup`), a abertura
e leitura (`opened`) e a listagem posterior (`listing`). O shell classifica
erros em inglês de arquivo não encontrado e permissão negada. Outras mensagens
ficam indeterminadas. A listagem não transfere nomes; informa se o diretório
parecia vazio, continha o alvo, continha apenas outras entradas ou se a
consulta falhou. Não é uma fotografia atômica. Um arquivo pode desaparecer
entre as operações, inclusive após uma leitura íntegra.

`next_boot.py` mantém o protocolo 01 consumido. O protocolo 02 exige seleção
explícita, verifica os registros anteriores e usa outro guard. Não inicia
reinicialização. A preparação não autoriza outra coleta. O shell do host e
o transporte simulado cobriram remoção antes e depois da abertura, falha de
listagem, erro de codificação e as três capturas virtuais.

## Mudança de boot — coleta 01 no Quest 3

O host confirmou o boot inicial, a desconexão e a resposta do novo boot.
A consulta sem root começou aos 9,47 s e terminou aos 9,49 s de uptime.
O pstore estava montado. `sys.boot_completed` não retornou valor nos dois
pontos; isso não equivale a zero. O arquivo `console-ramoops-0` não foi
confirmado como regular. Não houve abertura nem transferência do console.

Os identificadores de boot diferem; não se demonstrou que os boots foram
consecutivos ou que a consulta precedeu todos os consumidores. Não é
possível distinguir indisponibilidade, falta de visibilidade, remoção ou
perda do registro. Guard consumido. Evidência privada: `trim5-next-console-01`.

### Verificações posteriores no mesmo boot

O shell confirmou o mesmo identificador antes e depois de cada consulta.
Aos 117,94 s, `sys.boot_completed=1`, pstore montado e diretório com modo
0750. O teste de travessia (`-x`) passou, mas `ls -1A` falhou sem diagnóstico
preservado. `stat` no caminho exato do console retornou “No such file or
directory”, não “Permission denied”. Isso diferencia a resposta naquele
instante, sem explicar o resultado do teste `-f` aos 9,47 s ou demonstrar
que o diretório inteiro estava vazio. A listagem bem-sucedida anterior à
reinicialização pertence a outro boot.

O serviço `panicreporter` aparecia parado. Aos 158,75 s as propriedades
`ro.boottime.panicreporter` e `ro.boottime.adbd` não forneceram tempos
numéricos ao shell. Não ordenar o início desses serviços pela amostra.
Nenhum conteúdo de log foi solicitado. Registros privados:
`trim5-console-visibility-01` e `trim5-reporter-time-01`.

Para nova coleta, distinguir arquivo ausente de permissão negada e registrar
o resultado da listagem já na primeira consulta. Não extrapolar de uma
consulta tardia nem repetir o reset para tentar obter esses dados.

## Protocolo de mudança de boot

`next_boot.py` usa um guard próprio e o dispositivo da consulta 01.
Após consentimento, verifica em até 15 s o usuário shell, a versão do
kernel, a conclusão do boot e o identificador atual. Só então sinaliza
prontidão. O usuário pode reiniciar pelo menu normal, mantendo o USB
conectado. O programa não envia comando de reinicialização.

Há uma espera de até 120 s pela desconexão e outra de até 120 s pela volta
do ADB incluindo a consulta. Antes de acessar o pstore, o shell exige um
identificador válido e diferente; o host repete a comparação na resposta.
Uma reconexão no mesmo boot encerra a tentativa. Não há repetição automática.
Não tentar obter root durante a coleta. Interromper os comandos em caso de
conclusão incerta. O console fica apenas no diretório privado local.

Mudança do identificador não garante boots consecutivos. ADB disponível
não significa captura anterior aos consumidores. Mesmo uma leitura positiva
não prova qual boot originou o console nem a retenção em reset WARM.
`test-next-boot.py` usa shell local e transporte simulado, não o aparelho.

## Quest 3 — coleta 01

Uma consulta autorizada terminou com status remoto zero e resposta íntegra.
O Android já marcava `sys.boot_completed=1` nas duas amostras, cerca de
13 h 46 min após o boot. O intervalo observado foi de 30 ms. O teste de
arquivo regular retornou falso: `unconfirmed`, zero bytes transferidos
do console e nenhum `console.bin`. O ramo de abertura não foi exercitado.
Isso não comprova ausência, remoção, falta de permissão ou perda por reset.
Não houve reinicialização. Guard consumido; evidência privada em
`private-diagnostics/trim5-early-console-01/`.

## Escopo

`early_console.py` aguarda o dispositivo da consulta de acesso 01 e solicita
um único shell ADB, com 60 segundos para espera e execução juntas. Se o ADB
já estiver disponível, a coleta começa imediatamente. O coletor não espera
uma mudança de boot, não reinicia o aparelho e não inicia nenhum serviço.
É preciso autorização específica para coletar conteúdo privado.

O comando exige UID 2000, versão de kernel revisada, boot ID legível e
montagem pstore. Registra uptime e `sys.boot_completed` antes e depois da
consulta. Examina somente `console-ramoops-0`, sem PMSG. Se houver arquivo
regular, abre uma vez e usa o mesmo descritor para tamanho e transferência
base64. O kernel local em `fs/pstore/inode.c` publica o tamanho do registro
em `i_size`. O host verifica a resposta final, a consistência do boot,
a codificação e o tamanho (1 a 131.072 bytes), e calcula SHA-256 local.
Esse hash identifica a cópia recebida, não é uma segunda leitura independente.

`unconfirmed` não distingue ausência de falta de visibilidade. Um resultado
positivo não identifica o boot que originou o registro, nem comprova coleta
antes de todos os consumidores. A propriedade de boot pode estar indisponível.
Os identificadores, o quadro bruto e o console ficam em `private-diagnostics/`.
O guard é consumido antes de chamar o ADB. Falha ou timeout interrompem a
operação sem nova tentativa; conclusão incerta congela os comandos ao aparelho.

`test-early-console.py` executa um shell local com entradas sintéticas e ADB
simulado. Foram conferidos também três consoles de QEMU (4.084, 13.128 e
13.131 bytes). Isso não testa permissões, comandos do Android nem a janela
real de disponibilidade do ADB.
