---
name: editor-video-tarkov
description: "Use quando o usuário pedir para criar, cortar, editar, narrar, legendar, revisar ou publicar vídeos para TikTok/Reels/Shorts (9:16) ou YouTube (16:9) de qualquer nicho: cortes de live/podcast, vídeos de react, explicativos, curiosidades em loop, documentários curtos, tutoriais, reviews; criar motions/animações HTML5, legendas interativas, câmeras divididas com rastreio de rosto, roteiros com ganchos de alta retenção, ou chamar /editor-video-tarkov."
---

# editor-video-tarkov (Multi-Formato, Motion & Câmeras Inteligentes)

Sistema completo de edição audiovisual de alta retenção, para qualquer nicho, cobrindo **Reels/TikTok/Shorts (`9:16`)** e **YouTube (`16:9`)** com:
1. **Motions HTML5 + CSS3 + SVG** renderizados em Chrome headless (`triangulacao_mapa`, `dossie_card`, `timeline_passos`, `barras_comparativas`, `cta_comentario`) com fonte `Montserrat ExtraBold` real e acentuação UTF-8.
2. **8 Layouts Adaptativos de Câmera e Tela Dividida:** `split` (`36.5/63.5`), `split_50_50` (comparativo), `react_pip` (PiP arredondado com sombra fugindo dos botões da plataforma), `explicativo_cam_card` (apresentador no terço + card lateral/superior sem cobrir o rosto), `wide_frame` (sem corte), `full_aim` (com **trava de rosto YuNet** `trava_rosto: true`), `polaroid` e `motion` (+ `overlay_motion`).
3. **4 Modos de Legenda Interativa:** `seletiva` (`*OURO*`, `+VERDE+`, `!VERMELHO!`), `interativa_pop` (linha sempre centrada + brilho por palavra), `pilula_ativa` e `enfase_youtube` (só palavras-chave com aura neon).
4. **Banco de Ganchos** (`referencias/hooks.json`, 100 matrizes em 10 famílias) + guia de roteiro.
5. **Engenharia de Áudio e Render:** SFX sintéticos alinhados pelo **pico**, blocos de tensão sem música, master EBU R128 `-14 LUFS` em 2 passadas, H.264 `yuv420p`, grade de QA `qa_all_scenes.jpg` e validador técnico.
6. **Voz:** narração neural PT-BR (`edge-tts`) ou limpeza/sincronização de gravação de voz real do criador (`preparar-voz`).

---

## Instalação do ambiente (uma vez)

```bash
python scripts/tarkov.py instalar
```
Cria `~/.editor-video-tarkov/ambiente` (Python venv) com todas as dependências e baixa o modelo de rosto YuNet. Requer Python 3.10+, Node.js 20+ e Chrome/Edge (para os motions HTML5). Depois disso, `tarkov.py` re-executa automaticamente dentro do ambiente.

## Mapa da Skill (leia sob demanda)

| Arquivo / Pasta | Papel | Quando abrir |
|---|---|---|
| `perfis/padrao_vertical.json` | Perfil `9:16` (`1080×1920`, `< 48 MiB`) | Vídeos verticais |
| `perfis/padrao_youtube.json` | Perfil `16:9` (`1920×1080`, `enfase_youtube`) | Vídeos para YouTube |
| `guias/layouts-cameras-e-formatos.md` | Posicionamento de câmeras, legendas interativas, `9:16` vs `16:9` | Sempre que montar `plano.json` |
| `guias/roteiro-e-ganchos.md` + `referencias/hooks.json` | 100 matrizes de ganchos + estruturas de retenção de `30s` a `2m` | Ao criar/revisar roteiro |
| `guias/oficio-motion-camera-sfx.md` | Curvas de easing, speed-ramp casado, SFX no pico | Ao desenhar câmera, transições ou som |
| `guias/modos-narrativa-e-loop.md` | Corte dinâmico, curiosidade em loop, protocolo de publicação | Ao roteirizar e publicar |
| `aprendizados.md` | Regras aprendidas em campo | Antes de planejar e ao salvar feedbacks |

Para ajustar a identidade do canal, copie um perfil de `perfis/`, edite `handle`, cores e tipografia e passe com `--perfil caminho.json`.

---

## Comandos do Motor CLI (`scripts/tarkov.py`)

```bash
python scripts/tarkov.py --help
```

- `instalar` — Cria o ambiente portátil e baixa os modelos.
- `status [pasta]` — Lê/atualiza `_TARKOV/projeto.json` (etapas, versão do render, pendências).
- `escutar-live <url>` — Baixa só o áudio de uma live/VOD e lista os picos mais altos em `candidatos.txt`.
- `baixar-hd <url> -o <arq.mp4>` — Baixa fonte em `1080p` real (`yt-dlp -N 8`).
- `folha-guia <video.mp4> -o <guia.jpg>` — Folha numerada com caixa ciano `9:16` central.
- `achar-cam <video.mp4>` — Detecta rosto (YuNet) + borda da webcam com olhos em `35%` da altura.
- `ganchos [--familia X] [--busca Y]` — Consulta as 100 matrizes do banco de ganchos.
- `narrar <roteiro.json> -o <pasta>` — Narração PT-BR + EQ + alinhamento Whisper com ortografia travada pelo roteiro.
- `preparar-voz <audio> [--roteiro roteiro.json] -o <pasta>` — Limpa gravação de voz real, descarta retakes, enxuga pausas e gera `narr_meta.json`.
- `gerar-motion <spec.json> -o <motion.mp4>` — Renderiza motions HTML5/CSS3/SVG (`cta_comentario` aceita `handle`, `iniciais`, `subtitulo`, `badge`, `texto`).
- `polaroid <config.json> -o <pasta>` — Pilha de evidências Polaroid inclinadas.
- `renderizar <plano.json>` — Renderiza multi-cenas, aplica layouts, transições (`whip_pan_h/v`, `zoom_warp`), legendas, mixagem `-14 LUFS`, exporta versionado, cria `qa_all_scenes_vXX.jpg` e valida.
- `analisar-ref <video.mp4>` — Mede FPS, cortes, costura de split, fluxo óptico e LUFS de qualquer vídeo.
- `validar <video.mp4> [--perfil padrao_vertical|padrao_youtube]` — Portão técnico antes da entrega.

---

## Escolha Rápida de Formato & Layout por Pedido

1. **Corte de Live / Gameplay / Podcast (`9:16`, `20–32s`):** perfil `padrao_vertical` · cenas `split` · gancho em câmera lenta `0–1.8s` + `sub_drop` · legenda `seletiva` ou `interativa_pop`.
2. **React de Vídeo / Notícia (`9:16` ou `16:9`):** `react_pip` (`topo_esq` no `9:16`, `base_esq` no `16:9`), alternando para `split` ou `full_aim` (`trava_rosto: true`) nos momentos de choque.
3. **Explicativo / Análise (`16:9` ou `9:16`):** `explicativo_cam_card` quando entrar lista/card/print · no YouTube, `estilo_legenda: "enfase_youtube"` · feche com `cta_comentario`.
4. **Curiosidade / Mistério em Loop (`9:16`, `45–58s`):** misture `split`, `full_aim`, `wide_frame` e `polaroid` · zere a música em trechos de tensão (`blocos_sem_musica`) · costure a última frase na primeira com cauda de `0.04s` + `loop_riser`.
5. **Comparativo / Antes vs Depois:** `split_50_50` com `arquivo` + `arquivo_secundario`.

---

## Regras Inegociáveis

1. **Compatibilidade total (`yuv420p`):** nunca entregue `yuv444p`. Todo render passa por `tarkov.py validar`.
2. **Inspeção de 100% das cenas:** abra sempre `qa_all_scenes_vXX.jpg` antes de entregar para garantir que nenhum texto, card ou rosto foi cortado ou coberto.
3. **Olhos a `35%` e zonas mortas:** nunca posicione PiP ou texto importante em `base_dir` no `9:16` (botões da plataforma) nem deixe a cabeça colada no topo.
4. **Congruência literal:** o que a narração diz é exatamente o que o motion mostra (3 itens = 3 elementos).
5. **Respeite anti-bot:** nunca tente resolver CAPTCHA ou verificação humana ao publicar.
6. **Comunicação objetiva:** comece pelo resultado e liste os arquivos entregues com caminho completo.