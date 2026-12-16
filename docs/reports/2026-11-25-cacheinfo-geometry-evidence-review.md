# Cacheinfo, DT e envelope G — limites da evidência local

Revisão read-only de fontes e bytes históricos locais. Sem consultas ao Quest,
acesso físico, fontes candidatas, Kbuild ou alteração de loader.
Continua o [modelo de envelope](2026-11-25-cache-effect-envelope-host.md).
**B0 segue PENDING; nenhum G real foi demonstrado.**

## 1. O que cacheinfo realmente preenche nesta árvore

`arch/arm64/kernel/cacheinfo.c:85–105` preenche tipo/nível de folhas usando
CLIDR; esse corpo não fornece tamanho de linha via CCSIDR.

No caminho OF de `drivers/base/cacheinfo.c`:

- `cache_get_line_size()` (85–106) procura propriedades line-size e block-size
  por tipo de cache. Se ambas faltarem, não devolve erro ao caller.
- `cache_of_set_props()` (139–154) não exige que esse campo seja não nulo.
- `cache_setup_of_node()` (156–195) verifica percurso dos nós; sua condição de
  sucesso não é prova de presença de todas as propriedades geométricas.
- As folhas são alocadas com `kcalloc()` (319–322): campo não preenchido
  permanece zero nesse caminho, não uma descoberta de linha zero.
- `cache_shared_cpu_map_setup()` (218–258) registra máximo dos valores
  disponíveis. Esse máximo não prova que todas as folhas/CPUs foram cobertas.

Logo, topologia presente, inicialização bem-sucedida e um máximo não nulo são
evidências diferentes. Mesmo um valor plausível não demonstra envelope de efeitos
de uma operação de manutenção.

## 2. Lifetime e disponibilidade de API

`get_cpu_cacheinfo()` é declarado em `include/linux/cacheinfo.h:82` e retorna
estrutura per-CPU (`drivers/base/cacheinfo.c:23–32`), mas **não consta** no
Module.symvers fornecido. Não confundir declaração em header com import permitido.
Não resolver o endereço privado nem copiar caminho de per-CPU.

A lista `info_list` é liberada e zerada em `free_cache_attributes()` (291–300).
`cacheinfo_cpu_pre_down()` (659–665) chama essa liberação; callbacks são
registrados pelo framework de hotplug (668–672). Um ponteiro previamente visto
não fornece pin. O próprio helper inline de ID documenta lock cpuhp obrigatório
em `include/linux/cacheinfo.h:105–109`; isso não o transforma em API exportada.

`coherency_max_size` não é recalculado para baixo nesse caminho de free.
Não é uma fotografia completa da configuração atual nem prova de invariância
futura. Um valor histórico maior pode ser conservador em certos modelos, mas
isso não corrige ausência de dados nem demonstra a semântica necessária para G.

## 3. Leitura independente do DT histórico já existente

Arquivo local privado de captura: `quest3-live.dtb`.
698.964 bytes, SHA-256:
`e9796adf6ec30cc26da6be309774e33505ffc6b86ddce4f9af706eb42ec828b5`.

O leitor FDT read-only existente encontrou **6 nós device_type=cpu** e
**7 nós cache-level sob /cpus**. Em toda a árvore, zero ocorrências das
seguintes propriedades:

- `cache-line-size`, `cache-block-size`;
- `i-cache-line-size`, `i-cache-block-size`;
- `d-cache-line-size`, `d-cache-block-size`.

A inspeção textual do DTS histórico é compatível com essa ausência. Não foi
executado dtc nem alterado DT. O binário/captura permanece local e não foi
publicado nesta etapa.

Esses resultados não descrevem CPUs atualmente online, não provam qual DT está
ativo agora e não estabelecem geometria real. Também não concluem que o kernel
runtime usa exatamente o caminho fonte observado: build stock transitivo e
eventuais provedores/firmware requerem evidência própria.

## 4. CWG e CCSIDR não fecham a lacuna automaticamente

`setup_cpu_features()` (`cpufeature.c:3012–3018`) avisa que CWG zero implica
uma suposição `ARCH_DMA_MINALIGN`. O fallback não deve ser promovido a tamanho
medido ou limite G comprovado.

Existe leitura local de CCSIDR em KVM (`arch/arm64/kvm/sys_regs.c:98–110`),
mas ela escreve CSSELR, usa ISB e altera IRQs. É função static, dependente de
contexto; não é consulta pública sem efeitos para transplantar ao candidato.
Nenhum desses registradores foi lido nesta revisão.

## 5. Matriz de disposição

| Fonte de informação | Uso sustentado agora | O que não demonstra |
|---|---|---|
| CTR sanitizado público | Hipótese para passo S sistêmico | G, estabilidade/contexto até uso ou erratas |
| cache_line_size() exportado | Interface existente de máximo/fallback | Inventário completo e envelope G |
| cacheinfo per-CPU | Entendimento textual de topologia/lifetime | Import disponível ou pin de lista |
| DT capturado | Topologia histórica; propriedades geométricas ausentes | Tamanhos de linha/bloco reais |
| Código KVM/CCSIDR | Precedente de consulta com efeitos/contexto | API segura/exportada para o leaf |
| Modelo S/G host | Aritmética sob hipóteses explícitas | Validade física dessas hipóteses |

Próximo gate offline: obter fundamento arquitetural específico para os efeitos
das operações consideradas e identificar qual evidência pública de plataforma
poderia limitar G. Se faltar esse fundamento, manter bloqueio; não escolher
constante, página, CWG ou máximo de cacheinfo por conveniência.

Não há justificativa nesta etapa para adotar ABI v2 ou começar helper/build.
Suíte existente permanece com 70 grupos (sem grupo novo nesta revisão);
progresso global ~40% subjetivo.
