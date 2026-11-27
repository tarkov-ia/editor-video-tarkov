# Ofício de Câmera, Enquadramento 9:16, Motion e Som

Regras técnicas medidas em referências reais e consolidadas de fluxos profissionais de edição e produções reais. Quando um perfil em `perfis/<nome>.json` definir outro número, **vale o perfil**.

---

## 1. Os 4 Modos de Enquadramento Vertical (`1080×1920`)

Antes de escrever qualquer cena no `plano.json`, gere e olhe a folha-guia ciano (`tarkov.py folha-guia`). Escolha o modo conforme o conteúdo real do quadro:

| Modo no `plano.json` | Quando usar | Como o `tarkov.py` constrói |
|---|---|---|
| `"split"` | Streamer com webcam + gameplay simultâneo | Topo `1080×700` (`36.5%`, Lanczos + unsharp) + base `1080×1220` (`63.5%`) unidos por máscara cosseno suave em `y=700`. Desloca `gx` do jogo para não repetir a webcam embaixo. |
| `"full_aim"` | Ação, criatura ou personagem em tela cheia (`1080p+`) | Escala altura para `1920px` (`~3414×1920`) com Lanczos e rastreia horizontalmente o assunto de `x0_p` até `x1_p` (`0.0` = esquerda, `0.5` = centro, `1.0` = direita). |
| `"wide_frame"` | Documentos, pôsteres, mapas, código, HUD largo ou 2 personagens distantes | Fundo `1080×1920` escuro e desfocado (`boxblur=32`) + quadro `16:9` íntegro de `1024px` de largura centralizado em `y=815` com filete dourado sutil. **Zero corte lateral.** |
| `"polaroid"` | Fotos antigas, relatos de fórum, evidências arquivadas | Pilha cumulativa de fotos inclinadas (`-3.2°`, `+2.8°`...) com textura baixa resolução/CRT, legenda datilografada e sombra projetada. |

### Cuidados de enquadramento facial
- **Olhos a ~35% da altura** da faixa da câmera: em `achar-cam`, `cy` mira em `fy + fh * 0.62 - ch / 2` para dar respiro acima da cabeça e nunca degolar a testa.
- **Corte de barras da Twitch/YouTube:** quando a moldura da webcam termina dentro do vídeo (`by1 < H`) e sobra espaço abaixo do queixo, apara automaticamente os `14%` inferiores para remover `ÚLTIMO SUB` / metas.

---

## 2. Curvas de Câmera e Speed-Ramp (Nada Se Move Linearmente por Acaso)

No FFmpeg, **nunca** anime `w` e `h` dentro do filtro `crop` (ele não avalia `t` por frame em `w`/`h`). O `tarkov.py` usa `scale=w='...':h='...':eval=frame:flags=bicubic` seguido de `crop` centralizado ou guiado por `x_expr`.

Curvas suportadas por cena (`"curva"` no `plano.json`):
- `"ease_out"` (**padrão recomendado** para chegadas e revelações): `1 - (1 - u)^3` — entra vivo e assenta macio sem parar seco.
- `"speed_ramp_in"` (últimos `0.2–0.8s` antes de um corte forte): `u^4` (`power4.in`) — acelera para dentro do corte e corta no frame mais rápido.
- `"speed_ramp_out"` (chegada após corte rápido): `1 - 2^(-10*u)` (`expo.out`) — já nasce em alta velocidade na mesma direção e freia longo.
- `"punch"` (ênfase curta em frase-chave): `(1 - u)^2.5` com `z0 > z1` (ex.: `z0: 1.07 -> z1: 1.00` em `0.35s`).
- `"linear"` (deriva contínua sutil em cenas calmas): `u` (`z0: 1.00 -> z1: 1.08`).

### Regra matemática do Speed-Ramp entre cenas (em 1080p)
- Velocidade final do `power4.in` = `4 · D / T`; velocidade inicial do `expo.out` ≈ `6.93 · D / T`.
- Percurso máximo seguro em `1080p`: `~700 px` na saída e `~560 px` na chegada (acima de `~1200 px` o assunto sai do quadro antes do corte e sobram frames vazios).
- **Alternância em jump cuts:** em cortes seguidos da mesma câmera/cena, alterne escala aberta (`1.00`) e fechada (`1.08–1.14`) para disfarçar o corte seco, e nunca inverta a direção de zoom no meio do corte.

---

## 3. Legendas Seletivas e Badges Cravados no Corte

1. **Marcação limpa no `plano.json`:**
   - Palavras entre `*asteriscos*` viram **Dourado de destaque** (`#E3C35F` → ASS `&H005FC3E3&`).
   - Palavras entre `!exclamações!` viram **Vermelho Alerta/Terror** (`#FF4545` → ASS `&H004545FF&`).
   - Todo o resto permanece branco puro `#FFFFFF` em CAIXA ALTA, `2 a 5` palavras por linha, posicionado em `y=700` com micro-entrada `\move(540,707,540,700,0,90)`.
2. **Badges de Era / Contexto (`EraTag` em `y=115`):**
   - Quando um badge acompanha um bloco de cenas, seu início e fim devem cravar no **tempo exato do corte** (`out_s` / `out_e`), **nunca** no tempo da primeira palavra falada (evita vazar `3–8` frames na cena anterior).

---

## 4. Quando Usar HyperFrames / GSAP (Sobreposições ou Cenas Gráficas Complexas)

Para 95% dos cortes e documentários e cortes, o motor nativo do `tarkov.py` (`split` + `full_aim` + `wide_frame` + `polaroid` + `.ass`) é mais rápido, nítido e leve. Quando um vídeo exigir **infográfico animado, linha do tempo interativa ou card de UI em código** via `npx hyperframes`:
- Fixe a versão do pacote no projeto e componha com **CSS inline** no `index.html` (`<link>` externo altera métricas de fonte no render).
- Duração exata da raiz: `(N - 0.5) / fps` (evita gerar 1 frame extra por arredondamento).
- Use `data-motion-blur="on"` com `data-motion-blur-tier="filter"` (o modo padrão `"capture"` desenha elementos animados na frente dos cards).
- Todo tween encadeado usa `fromTo` com `lazy: false`; quando `opacity > 0` no início, adicione `immediateRender: false` e fixe `tl.set(alvo, {transformOrigin: ...}, inicio)`.
- Texto com gradiente (`background-clip: text`): adicione `display: inline-block; padding: 0.1em 0.14em; margin: -0.1em -0.14em;` para não decepar a última letra.
- Meça layout somente dentro de `document.fonts.ready.then(...)` e confira snapshots de entrada, ápice e saída antes do render final.

---

## 5. Engenharia de Som, SFX no Pico e Masterização `-14 LUFS`

1. **Sincronia pelo PICO (não pelo frame zero do arquivo):**
   - Todo efeito em `scripts/audio_synth.py` (e qualquer `.wav` externo medido por `measure_wav_peak`) informa `pico_s` (tempo útil até o pico de energia).
   - O `tarkov.py renderizar` posiciona automaticamente o início do áudio em `t_evento - pico_s` quando `"alinhar": "pico"` (padrão para `whoosh` e `riser`), cravando o ápice do som exatamente no frame do corte!
   - Impactos (`sub_drop`, `bass_hit`, `shutter`, `ping`) alinham o transiente de ataque (`"alinhar": "inicio"`) no frame do evento.
2. **Hierarquia e Escalada:**
   - Máximo de **3 camadas simultâneas** num único momento (principal + sub grave + detalhe agudo).
   - **Respiro dramático:** deixe `0.5–1.0s` de queda na trilha (`dips_musica` a `-14 dB`) antes da maior virada ou revelação.
   - **Tensão crua ao vivo (`blocos_sem_musica`):** em encontros assustadores ou reações históricas de live, zere `100%` da música (`gain = 0.0` com rampa suave de `120ms` nas bordas) e não coloque SFX sintético por cima.
   - **Variação:** nunca repita exatamente a mesma semente/arquivo de `whoosh` sem variar `seed` ou espaçar.
3. **Níveis e Masterização EBU R128 em 2 Passadas:**
   - Voz ativa normalizada para `-14.2 dBFS RMS` com filtro `highpass=80Hz` + compressão leve (`3:1`) e micro-fades de `25ms` em todo corte seco (zero estalo).
   - Música em `-18 dB RMS` livre e com ducking automático de `-8.5 dB` (`~ -25 dB RMS`) sob cada fala.
   - Master final obrigatório em **2 passadas** (`loudnorm=I=-14:TP=-1.0:LRA=6:linear=true`).
