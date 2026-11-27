# Guia de Layouts, Câmeras Divididas, Legendas Interativas e Formatos (`9:16` vs `16:9`)

Consolidado a partir de medições reais em vídeos de referência de alta retenção (FPS, cortes, costura de split, zoom e fluxo óptico) e de produções aprovadas.

---

## 1. Diferenças Essenciais: Reels/TikTok/Shorts (`9:16`) vs YouTube (`16:9`)

| Critério | Vertical `9:16` (`perfis/padrao_vertical.json`) | Horizontal `16:9` (`perfis/padrao_youtube.json`) |
|---|---|---|
| **Resolução e Bitrate** | `1080×1920` · `< 48 MiB` (`maxrate 6200k`) | `1920×1080` (ou `4K`) · `maxrate 12000k` |
| **Gancho Inicial** | `0.0–1.8s` in media res imediato (zero "fala galera") | `0.0–15s` entregando a promessa visual + prova do resultado logo nos primeiros `5s` |
| **Cadência de Cortes** | A cada `1.8s – 4.0s` (altíssima densidade) | A cada `3.5s – 8.0s` (respira nas ideias; alterna zoom `100% ↔ 122%` nos cortes secos) |
| **Legendas** | `"seletiva"` ou `"interativa_pop"` em `y=700` (muita gente assiste sem som ou no transporte) | `"enfase_youtube"` em `y=905` (**sem legenda constante**; só palavras/frases-chave com brilho difuso `\blur14`) |
| **Zonas Mortas de UI** | Evitar `x > 910` (botões like/comentário/salvar à direita) e `y > 1520` (descrição e música embaixo) | Evitar apenas o canto inferior direito `x > 1680, y > 960` (marca d'água/tempo do player) |
| **Fechamento** | Loop infinito (`< 58s`) sem despedida | CTA visual rápido (`cta_comentario` digitando nos últimos `5s`) |

---

## 2. Posicionamento Inteligente de Câmeras Divididas por Tipo de Vídeo

Use o campo `"mode"` de cada cena no `plano.json` para adaptar o layout ao papel daquele momento (você pode misturar vários modos no mesmo vídeo!):

### A. Gameplay / Live / Tela + Pessoa (reação) (`"mode": "split"`)
- **Vertical `9:16`:** Câmera no topo (`36.5%` = `700px`, ou ajustável via `"split_ratio": 0.35..0.45`) + jogo embaixo (`63.5%` = `1220px`), unidos por máscara cosseno escura em `y=700`.
- **Regras de ouro do rosto:**
  - Olhos alinhados em **35% da altura da câmera** (`y ≈ 245px`), dando espaço acima da cabeça e fugindo da barra superior do TikTok (`y < 110px`).
  - Remove automaticamente `14%` da base da caixinha da webcam (limpa letreiros de overlay, como "último inscrito") e desloca o jogo (`gx0`) para nunca duplicar a webcam na metade inferior.

### B. Vídeo de React (`"mode": "react_pip"`)
- **Quando usar:** Reagindo a trailers, clipes virais, vazamentos ou notícias onde o vídeo reagido precisa ser visto inteiro.
- **Como funciona:** O conteúdo principal ocupa o quadro (`full_aim` ou `wide_frame`), e a câmera do criador entra numa **janela flutuante com cantos arredondados (`28px`), borda fina dourada/neon e sombra projetada**.
- **Posicionamento seguro (`"pip_pos"`):**
  - No **`9:16`:** use `"topo_esq"` (padrão, `x=44, y=130`) ou `"topo_centro"` (`y=125`). **Proibido** `"base_dir"` no vertical (fica embaixo dos ícones do TikTok/Reels!).
  - No **`16:9`:** use `"base_esq"` (`x=56, y=680`), `"topo_dir"` ou `"topo_esq"`.
- **Dinamismo de React:** Em momentos calmos use `"pip_escala": 0.26`; quando o criador tiver um choque/reação forte, alterne num corte para `"pip_escala": 0.36` ou troque a cena para `"split"` / `"full_aim"` no rosto por `2s`!

### C. Vídeo Explicativo / Análise (`"mode": "explicativo_cam_card"`)
- **Padrão medido em referência real:** O rosto nunca briga por espaço com um card, lista ou print!
- **No `16:9` (YouTube):** O apresentador recebe zoom suave (`~135%`) com olhos em `35%` da altura e vai para o **terço esquerdo (`x=540`)** (ou direito com `"lado_cam": "dir"`), abrindo `~1050px` limpos do lado oposto para exibir `arquivo_secundario` (card animado, print, mapa, código) com sombra.
- **No `9:16` (Reels/TikTok):** O card/print explicativo fica na **zona nobre de leitura** (`y=190..980`, `980px` de largura, zero corte!), enquanto o apresentador fica perfeitamente enquadrado na base (`y=1040..1920`, mantendo o rosto acima da legenda da plataforma em `y ≈ 1320`) ou no topo.

### D. Comparação / Antes vs Depois / Versus (`"mode": "split_50_50"`)
- **Padrão medido em referência real:**
  - Em **`9:16`:** Divide `960px` em cima (`arquivo`) vs `960px` embaixo (`arquivo_secundario`) com filete divisório dourado de `4px`.
  - Em **`16:9`:** Divide `960×1080` na esquerda (`arquivo`) vs `960×1080` na direita (`arquivo_secundario`) — perfeito para `produto A vs produto B`, `antes vs depois` ou `PS5 vs PC`.

### E. Curiosidade / Dossiê / Evidência (`"mode": "wide_frame"` e `"polaroid"`)
- Sempre que a imagem original for `16:9` e contiver texto, pôster, documento, código ou dois elementos nas extremidades, use `"wide_frame"` (`1024px` no vertical) ou `"polaroid"` para **preservar 100% da informação horizontal**.

### F. Apresentador / Gameplay Tela Cheia com Rastreio (`"mode": "full_aim"` + `"trava_rosto": true`)
- Ativando `"trava_rosto": true`, o `motion_fx.py` roda o YuNet ao longo do trecho com suavização exponencial, mantendo os olhos cravados em `35%` da altura mesmo se a pessoa se inclinar na cadeira .

---

## 3. Os 4 Estilos de Legenda Interativa (`"estilo_legenda"` no `plano.json`)

1. **`"seletiva"` (Padrão Shorts/TikTok limpo):**
   - Frases curtas (`2–5` palavras) em `y=700`, sem caixa preta, com micro-slide `7px` (`90ms`). Use `*palavra*` para Dourado (`#E3C35F`), `+palavra+` para Verde (`#10B981`) e `!palavra!` para Vermelho (`#FF4545`).
2. **`"interativa_pop"` (Linha Sempre Centrada + Acendimento por Palavra):**
   - Lê os tempos exatos por palavra (`palavras` do `narr_meta.json` ou lista no plano).
   - Monta blocos de `3–4` palavras **100% centralizados do início ao fim** (nunca entorta a linha!). Palavras futuras ficam em branco translúcido, palavras já ditas ficam brancas sólidas, e a **palavra pronunciada agora ganha brilho difuso `\blur10` + destaque de cor**!
3. **`"pilula_ativa"` (Pílula de Alto Contraste na Palavra Falada):**
   - Destaca cada palavra dita com fundo estilo pílula escura/colorida (`BorderStyle=3`), ideal para cortes ultra-rápidos de reação.
4. **`"enfase_youtube"` (Padrão YouTube `16:9`):**
   - Não exibe legenda comum. Renderiza apenas os itens marcados com `"enfase": true` (ou todos se você colocar só as chaves na lista `legendas`) usando **dupla camada ASS**: camada de trás com `\blur14` colorido criando neon suave + camada da frente nítida com pop elástico (`115% -> 100%`).

---

## 4. Gerador Nativo de Motions e Transições (`tarkov.py gerar-motion` & `transicao_entrada`)

Escolha a metáfora visual que melhor ilustra a frase narrada. Para cenas rápidas sem precisar abrir editor, use `tarkov.py gerar-motion <spec.json> -o <motion.mp4>`:
- `"tipo": "timeline_passos"` — Linha de etapas numeradas (`1 -> 2 -> 3...`) acendendo o passo ativo com glow .
- `"tipo": "card_checklist"` — Card de vidro escuro com selo no canto superior direito e itens entrando em cascata de `3 frames` .
- `"tipo": "barras_comparativas"` — Barras animadas com contador numérico acelerado .
- `"tipo": "cta_comentario"` — Caixa de comentário digitando em tempo real (`~23 chars/s`) e clicando em `Comentar` .

E em qualquer cena do `plano.json`, adicione `"transicao_entrada": "whip_pan_h" | "whip_pan_v" | "zoom_warp"` para transições com desfoque direcional e speed-ramp casado .
