# Modos de Narrativa, Loop Infinito e Publicação

Guia prático de retenção para os dois formatos mais fortes em vídeo curto vertical e protocolo seguro de postagem. Serve para qualquer nicho: games, tecnologia, negócios, educação, true crime, ciência, esportes, tutoriais, podcasts.

---

## 1. Estrutura A — Corte Dinâmico (`20s a 32s`)

Ideal para momentos explosivos de live, podcast, entrevista, esporte ou reação.

1. **`0.0s – 1.8s` · Gancho In Media Res (sem contexto lento):**
   - Abra com um flash de `1.5–2.0s` do instante mais tenso/visual do próprio clipe em câmera lenta (`speed: 0.55–0.75`), zoom `1.00 -> 1.12` (`ease_out`), áudio original mutado e apenas um `sub_drop` cinematográfico.
2. **`1.8s – Clímax` · Escalada sem gordura:**
   - Volte para o início da ação cortando todas as pausas acima de `0.35s`.
   - Mantenha tomadas curtas (`2.2s a 4.8s`), usando `whoosh` discreto nas elipses temporais.
   - A música entra exatamente na virada `~1.8s` (quando termina o gancho em câmera lenta).
3. **`Clímax - 1.0s` · O vácuo antes do impacto:**
   - Derrube a música em `-14 dB` (`dips_musica`) durante `~1.0s` na frase que prepara o susto, a piada ou a revelação.
4. **`Clímax -> Final` · Reação + fechamento rápido:**
   - Solte o `bass_hit` junto com o grito/reação e encerre `1.5–2.0s` após o payoff (nunca deixe `5s` de conversa morna no final).

---

## 2. Estrutura B — Documentário Curto / Curiosidade em Loop Infinito (`45s a 58s`)

Ideal para mistérios, curiosidades, bastidores, teorias, histórias reais e "você sabia?". **Sempre abaixo de `60s`** para maximizar taxa de replay no TikTok/Shorts. Para versões de `90s–2min`, repita o Ato 1 com mais micro-revelações (uma a cada `15–20s`).

### Arquitetura em 3 Atos com costura de loop
1. **Ato 1 (`0s – ~34s`) · Gancho-pergunta + origem + escalada:**
   - **Frase 0 (`0.0s – 2.3s`):** pergunta magnética direta (`"Por que [fato absurdo] existe?"`) sobre imagem de impacto em `split` ou `full_aim` + impacto sonoro no tempo `0.00s`.
   - **Origem (`2.4s – 17s`):** contexto histórico alternando `wide_frame` (documentos/pôsteres/código sem corte), `polaroid` (3 evidências empilhadas com `shutter` sincronizado) e `full_aim`.
   - **Evolução (`17s – 34s`):** como a história mudou, acelerando levemente tomadas longas (`speed: 1.15–1.45`) e preparando a virada (`"Só que *anos depois*, tudo mudou."`).
2. **Ato 2 (`~34s – ~49s`) · Prova viva (tensão pura):**
   - Corte direto para a prova real (imagem, vídeo ou áudio original, sem barras de overlay).
   - **Regra de ouro:** adicione o intervalo em `blocos_sem_musica`. Zero trilha, zero whoosh sintético — apenas o som original comprimido para a prova dominar (`fade_out_black: 0.65` se quiser apagão).
3. **Ato 3 (`~49s – ~58s`) · Revelação + ponte de loop:**
   - Retorne com impacto sonoro + imagem-prova em `wide_frame` + close em `full_aim`.
   - **A ponte de loop (últimos `1.2s`):** termine a narração com um conector suspenso, sem ponto final entoado:
     - Final: `"...mas *quase ninguém sabe*"` + `loop_riser` crescendo até o último frame e cortando seco em `0.04s` de cauda.
     - Recomeço (`0.0s`): repete a pergunta do gancho + impacto resolvendo o riser.

---

## 3. Protocolo de Publicação (TikTok / Reels / Shorts)

1. **Verificação pré-upload:**
   - Rode `python scripts/tarkov.py validar <video.mp4>` e confirme tamanho dentro do orçamento do perfil (`< 48 MiB`), `1080×1920`, `yuv420p` e `-14 LUFS`.
2. **Legenda e hashtags:**
   - 1 frase curta de curiosidade/pergunta que estimule comentário + 5 a 6 hashtags de alta busca do seu nicho.
   - Confirme a legenda com o criador antes de publicar.
3. **Trava de segurança e anti-bot:**
   - **PROIBIDO** tentar resolver, clicar ou contornar qualquer CAPTCHA / desafio anti-bot. Se a plataforma exibir verificação humana ou pedir confirmação de login, pare e deixe o criador concluir na janela visível.
4. **Contas novas:**
   - `0–5` views nas primeiras `24–48h` em contas recém-criadas, com upload por desktop e sem aquecimento mobile, costuma ser quarentena anti-spam. Confira o painel de análise por restrições; sem restrição, nunca apague e repostar o mesmo arquivo.