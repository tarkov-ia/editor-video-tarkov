# Caderno de Aprendizados — editor-video-tarkov

Histórico vivo de regras validadas na prática em produções reais. Toda correção ou preferência que valha para vídeos futuros entra aqui antes de modificar o ofício ou o perfil.

## Já consolidados na skill e no `tarkov.py`

- [x] `render` · Sempre forçar `format=yuv420p` no fim do filtro e `-profile:v high -level:v 4.1 -pix_fmt yuv420p -colorspace bt709 -movflags +faststart`. Sem isso, `libx264` com `.ass` pode gerar `High 4:4:4 Predictive (yuv444p)`, que não abre no Windows/celular · `scripts/tarkov.py` + `SKILL.md`
- [x] `publicar` · Manter renders verticais finais abaixo de `48 MiB` porque muitos uploads web rejeitam arquivos acima de `50 MiB`. O `tarkov.py` calcula o bitrate dinamicamente a partir de `limite_mb_upload` e da duração · `perfis/*.json`
- [x] `fontes` · Nunca baixar fontes em `720p` nem aplicar corte central `9:16` às cegas. Baixar sempre `1080p` (`yt-dlp -N 8`), gerar folha-guia com caixa ciano `9:16` e usar `wide_frame` em pôsteres, mapas, códigos e documentos · `tarkov.py folha-guia` + `renderizar`
- [x] `qa` · Inspecionar grade com **100% das cenas** (`qa_all_scenes.jpg`) antes de entregar. Amostrar só 4 frames deixa passar cortes ruins nas cenas intermediárias · `tarkov.py renderizar`
- [x] `legenda` · Legenda limpa no eixo `y=700` (`Montserrat ExtraBold 46px`, sem caixa preta, contorno fino + sombra suave), destacando com cor **apenas as palavras emocionais/chave** (nunca karaokê frenético palavra a palavra) · `perfis/padrao_vertical.json`
- [x] `split` · Proporção `36.5%` câmera no topo / `63.5%` conteúdo embaixo, unidas por degradê cosseno escuro suave, aparando `14%` da base da caixinha da webcam para esconder letreiros de overlay · `tarkov.py achar-cam` + `renderizar`
- [x] `audio` · Durante inserções de reação real de tensão (terror, suspense, grito), zerar 100% a música de fundo e os SFX sintéticos (`blocos_sem_musica`) para o áudio cru dominar · `tarkov.py renderizar`
- [x] `narrativa` · Em vídeos de curiosidade (`45–58s`), usar fechamento em loop infinito com corte de áudio em `0.04s` + riser que corta seco no sub-bass drop do frame `0` · `guias/modos-narrativa-e-loop.md`
- [x] `multiformato` · Separar comportamento de legenda e câmera entre Reels/TikTok (`9:16`, legenda `seletiva` ou `interativa_pop` sempre centrada, PiP fugindo de `base_dir`) e YouTube (`16:9`, `enfase_youtube` com brilho `\blur14` só nas palavras-chave, `explicativo_cam_card` levando o apresentador ao terço oposto e olhos cravados a `35%` via YuNet) · `guias/layouts-cameras-e-formatos.md`
- [x] `ortografia_narracao` · Quando a voz vem de roteiro conhecido (`tarkov.py narrar`), usar o Whisper apenas para os milissegundos e projetar 100% da grafia original do roteiro (`_alinhar_ortografia_roteiro`), impedindo trocas fonéticas em nomes próprios estrangeiros · `tarkov.py`
- [x] `motion_congruencia_e_html5` · **Regra de Congruência Literal:** se a narração diz *"3 pontos"*, o motion NUNCA pode mostrar 4 caixas genéricas — deve mostrar exatamente **3 pontos** (`triangulacao_mapa`). Além disso, `cv2.putText` foi abolido (sem acento/visual amador) em favor do motor `render_html_motion.mjs` (HTML5 + CSS3 + SVG + `Montserrat ExtraBold` real via Chrome headless) · `render_html_motion.mjs` + `motion_fx.py`

## Novos aprendizados pendentes de revisão
<!-- Formato: - [ ] <etapa> · <o que foi pedido, com contexto> · <dd/mm/aaaa> -->