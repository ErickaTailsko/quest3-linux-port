# Trim4 — otimização por tamanho, sem cortes de subsistemas

## Preparação histórica; build agora concluído

Resultado posterior: **image_size de 26,75 MiB**, redução de 4,5 MiB e
pedido arredondado de 28 MiB. Veja o
[resultado medido](2026-11-30-usb-trim4-result.md).
As referências a pendência abaixo descrevem a preparação, não o estado final.

Candidato offline separado para reduzir o pedido contíguo após o ensaio
31,25 MiB retornar NULL. Não houve novo comando no Quest, carga de módulo,
mudança de tamanho de ensaio, staging ou handoff.

O fragmento `quest3/usb-trim/trim4.fragment` troca somente a escolha Kconfig
de otimização:

| Chave | Trim3 | Trim4 |
|---|---|---|
| CC_OPTIMIZE_FOR_PERFORMANCE | y | n |
| CC_OPTIMIZE_FOR_SIZE | n | y |

`init/Kconfig:1382–1406` oferece essa escolha; `Makefile:794–799` a traduz de
`-O2` para `-Os`. O Kconfig normalizado contém exatamente essas duas diferenças.
Não há corte de drivers, diagnósticos, proteções, filesystems ou protocolos
além dos já pertencentes ao trim3. Desempenho e comportamento runtime podem
mudar; otimização por tamanho não é equivalência binária/ABI stock.

Config: `quest3/configs/usb-trim4.config`, SHA-256
`74e65593f54c827c750a1a4a21b1a1a734be5a0994f795eeead9fa0cf22498ac`.
Baseline trim3:
`8ded98e4406cb925afd6bcc2a606d36ba31fa1cd9173259a1c3b02ea3d141206`.
Diff: `quest3/usb-trim/trim4-config.diff`.

## Build separado e interrupção registrada

Fonte `dbc2bc83a2b673f5d1c24ee9dadb0cd708ffda3f`, Android Clang 14.0.7,
Full LTO. Diff tracked do kernel permanece somente `scripts/extract-cert.c`
revisado, com HOSTCFLAGS=-DOPENSSL_NO_ENGINE. Não há patch de driver/loader.

Saída `.work/usb-trim4-build-out/`, semeada por cópia da saída trim3.
Os 9.380 arquivos regulares originais foram inventariados antes da cópia.
Esse método não é build frio nem demonstra reprodutibilidade.
Release novo: `5.10.246-gd7102a837402-q3-usb-trim4-size`.
Alvo Image, -j2; não é build do conjunto completo de módulos.

A primeira invocação foi interrompida pelo timeout de 120 segundos da ferramenta
(SIGTERM, sem resultado de make). Seu registro está fechado e preservado em
`private-diagnostics/usb-trim4-build-01/`; **o Image herdado da cópia não é
resultado trim4 validado**. Reconciliação local confirmou ausência de processo
de build sobrevivente. Houve warning no host modpost sobre descarte de const,
preservado no log; não se descreve a primeira invocação como warning-free.

Uma continuação incremental somente no host foi iniciada com limite de 3.600 s,
log e resultado separados em `private-diagnostics/usb-trim4-build-02/`.
Isso não repete uma operação no aparelho nem altera journals CMA consumidos.

Reprodução offline, sempre em saída nova:

```sh
# Preparar sources/toolchain/patch host conforme docs/BUILD.md primeiro.
mkdir .work/usb-trim4-new-out
cp quest3/configs/usb-trim4.config .work/usb-trim4-new-out/.config
Q3_OUT="$PWD/.work/usb-trim4-new-out" \
Q3_LOCALVERSION=-gd7102a837402-q3-usb-trim4-size \
  tools/q3make -j2 HOSTCFLAGS=-DOPENSSL_NO_ENGINE Image
python3 tools/verify-usb-trim4.py --out .work/usb-trim4-new-out
```

Não usar o helper antigo prepare-usb-trim.py com perfil inventado: ele ainda
oferece somente trim1/2/3. O config completo normalizado trim4 está preservado.

## Verificações e integração offline

`tools/verify-usb-trim4.py` exige o hash do baseline e exatamente o delta de
otimização, sem omissões/duplicatas de chaves. Herda os requisitos trim3,
release específico e teto de image_size 32 MiB. Confere comandos de nove
unidades: QMP/AOSS, SCM, core/glue DWC3, ECM e ramoops, exigindo `-Os` e flags
CFI/SCS/Full LTO/PAC/BTI, sem overrides conflitantes. Isso não é análise
exaustiva de cada instrução ou closure de dependências.

O teste sintético novo recusa cortes de proteção, configuração incompleta,
otimização conflitante, BTF e Image além do teto. Suíte registrada: **87 grupos,
zero falhas/ignorados**; nenhum resultado novo de hardware é contado nessa suíte.

Em paralelo, reutilizada a captura DT mais recente já autorizada, **sem nova
extração**. Gerado alvo USB2 privado pelas sete mudanças já revisadas; parser e
dtc binário conferem PHYs, reservas e todas as outras propriedades, inclusive
capabilities do hipervisor, preservados. Os negativos existentes passaram.
Warnings dtc permanecem privados, não foi alegado DT warning-free.

Initramfs existente rechecado: 595.037 bytes, 12 entradas newc, BusyBox estático
ARM64; applets/sintaxe de init/shell/opções telnetd passaram em QEMU userspace.
Não é emulação do kernel, enumeração ECM ou prova de retenção de logs.
Os artefatos userspace e resultados anteriores não foram reescritos.
Evidência privada: `private-diagnostics/usb-trim4-payload-host-01/`.

## Gate de conclusão

Aguardar conclusão conhecida do build; só então medir header, verificar os
comandos/config/símbolos, comparar image_size e conferir inventário original.
Nenhuma economia de bytes ou solicitação CMA menor foi demonstrada ainda.

Mesmo uma redução medida não demonstrará capacidade do CMA, posse/lifetime,
publicação de cache ou boot. B0 do leaf, DMA/SMMU/shutdown e logs recuperáveis
continuam gates independentes. Não trocar hash nem reutilizar autorização CMA
para testar o candidato. Sem commit/push.
