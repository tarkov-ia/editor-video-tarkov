# 🎬 editor-video-tarkov

**Skill de edição de vídeo para agentes de IA** — transforma Claude Code, Codex, Antigravity (e outros agentes com *Agent Skills*) em um editor completo de vídeos de alta retenção para **TikTok / Reels / Shorts (`9:16`)** e **YouTube (`16:9`)**, para qualquer nicho.

![Preview das 28 cenas do vídeo de exemplo](examples/preview_cenas.jpg)

▶️ **Vídeo de exemplo (2 min, `1080×1920`, `-14 LUFS`, produzido 100% com esta skill):** [`examples/demo_vertical_2m.mp4`](examples/demo_vertical_2m.mp4)

---

## ✨ O que ela faz

| Recurso | Detalhes |
|---|---|
| **8 layouts de câmera / tela dividida** | `split`, `split_50_50`, `react_pip`, `explicativo_cam_card`, `wide_frame`, `full_aim`, `polaroid`, `motion` |
| **Trava de rosto (YuNet)** | Olhos cravados a `35%` da altura mesmo se a pessoa se mexer |
| **4 modos de legenda interativa** | `seletiva`, `interativa_pop`, `pilula_ativa`, `enfase_youtube` (palavra falada acende com glow) |
| **Motions HTML5 + CSS3 + SVG** | Cards, timelines, barras, triangulação, CTA de comentário — renderizados em Chrome headless com fonte real e acentos |
| **Transições direcionais** | `whip_pan_h`, `whip_pan_v`, `zoom_warp` com speed-ramp casado |
| **Banco de ganchos** | `referencias/hooks.json` — 100 matrizes em 10 famílias + guia de roteiro |
| **Voz** | Narração neural PT-BR *ou* limpeza e sincronização da **sua própria gravação** (corta retakes e pausas) |
| **Áudio profissional** | SFX sintéticos alinhados pelo pico, blocos sem música, master `-14 LUFS` em 2 passadas |
| **Qualidade garantida** | Grade de QA com 100% das cenas, validador `yuv420p`/resolução/tamanho/loudness |
| **Autônomo** | `tarkov.py instalar` cria o ambiente completo em um comando |

---

## 📦 Instalação

> Pré-requisitos: **Python 3.10+**, **Node.js 20+**, **Git** e **Chrome ou Edge** (para os motions HTML5). Funciona em Windows, macOS e Linux.

### 1) Baixe a skill

```bash
git clone https://github.com/Wesley1302/editor-video-tarkov.git
```

### 2) Copie a pasta para o seu agente

| Agente | Pasta de destino (global) |
|---|---|
| **Claude Code** | `~/.claude/skills/editor-video-tarkov` |
| **OpenAI Codex CLI** | `~/.codex/skills/editor-video-tarkov` (ou `.agents/skills/editor-video-tarkov` no projeto) |
| **Google Antigravity** | `~/.gemini/config/skills/editor-video-tarkov` (ou `.agents/skills/editor-video-tarkov` no projeto) |
| **Cursor / Windsurf / outros** | A pasta de *skills* ou *rules* do agente (aponte para o `SKILL.md`) |

**macOS / Linux**
```bash
# Claude Code
mkdir -p ~/.claude/skills && cp -r editor-video-tarkov ~/.claude/skills/
# Codex CLI
mkdir -p ~/.codex/skills && cp -r editor-video-tarkov ~/.codex/skills/
# Antigravity
mkdir -p ~/.gemini/config/skills && cp -r editor-video-tarkov ~/.gemini/config/skills/
```

**Windows (PowerShell)**
```powershell
# Claude Code
Copy-Item -Recurse .\editor-video-tarkov "$HOME\.claude\skills\editor-video-tarkov"
# Codex CLI
Copy-Item -Recurse .\editor-video-tarkov "$HOME\.codex\skills\editor-video-tarkov"
# Antigravity
Copy-Item -Recurse .\editor-video-tarkov "$HOME\.gemini\config\skills\editor-video-tarkov"
```
*(crie a pasta `skills` antes se ela não existir)*

### 3) Instale o ambiente (uma vez)

```bash
python scripts/tarkov.py instalar
```
Cria `~/.editor-video-tarkov/ambiente` com `faster-whisper`, `opencv`, `edge-tts`, `yt-dlp`, `ffmpeg` embutido e baixa o modelo de rosto YuNet.

### 4) Use

Abra o agente e peça em linguagem natural, por exemplo:

> *"Use a skill editor-video-tarkov para criar um vídeo vertical de 1 minuto explicando [tema], com gancho forte, legendas interativas e motions."*

Ou chame `/editor-video-tarkov`. O agente lê o `SKILL.md`, escolhe layouts, roteiro e motions e roda o motor `tarkov.py`.

---

## 🧰 CLI rápido

```bash
python scripts/tarkov.py --help
python scripts/tarkov.py ganchos --listar-familias
python scripts/tarkov.py baixar-hd <url> -o fonte.mp4
python scripts/tarkov.py folha-guia fonte.mp4 -o guia.jpg
python scripts/tarkov.py narrar roteiro.json -o saida/
python scripts/tarkov.py preparar-voz minha_voz.m4a --roteiro roteiro.json -o saida/
python scripts/tarkov.py gerar-motion spec.json -o motion.mp4
python scripts/tarkov.py renderizar plano.json
python scripts/tarkov.py validar video.mp4
```

Personalize o canal copiando `perfis/padrao_vertical.json` (ou `padrao_youtube.json`) e editando `handle`, cores e tipografia; use com `--perfil meu_perfil.json`.

---

## 🗂️ Estrutura

```
editor-video-tarkov/
├── SKILL.md              # instruções para o agente
├── scripts/              # tarkov.py, motion_fx.py, audio_synth.py, render_html_motion.mjs
├── guias/                # layouts, ofício de motion/SFX, narrativa e roteiro
├── perfis/               # perfis 9:16 e 16:9
├── referencias/hooks.json
├── fontes/               # Montserrat ExtraBold
├── aprendizados.md       # lições de campo
└── examples/             # vídeo e preview de exemplo
```

---

## 📄 Licença

**Proprietária / Source-Available.** O código está aberto para leitura e uso pessoal, educacional e de avaliação. **Revenda, redistribuição e uso comercial exigem licença comercial** — veja [`LICENSE`](LICENSE). Para licença comercial, entre em contato pelo perfil do repositório.