/**
 * Renderizador HTML5 + CSS3 + SVG quadro-a-quadro via Chrome DevTools Protocol (Node v24 nativo, zero npm deps!).
 * Substitui qualquer desenho básico de OpenCV por tipografia real (@font-face Montserrat ExtraBold + Segoe UI),
 * acentuação UTF-8 completa, glassmorphism, filtros SVG de glow e animações determinísticas a 30/60 fps.
 */
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const FONT_PATH = path.resolve(__dirname, "..", "fontes", "Montserrat-ExtraBold.ttf").replace(/\\/g, "/");

const CHROME_CANDIDATES = [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
];

function findBrowser() {
  for (const p of CHROME_CANDIDATES) {
    if (fs.existsSync(p)) return p;
  }
  throw new Error("Nenhum Chrome/Edge encontrado para renderizar HTML5 motion.");
}

function buildHtml(spec) {
  const W = spec.largura || 1080;
  const H = spec.altura || 1920;
  const isVert = H > W;
  const cor = spec.cor || "#E3C35F";
  const corNeg = spec.cor_negativa || "#FF4545";
  const corOk = spec.cor_positiva || "#10B981";
  const fontBase64 = fs.existsSync(FONT_PATH) ? fs.readFileSync(FONT_PATH).toString("base64") : "";
  const specJson = JSON.stringify(spec);

  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<style>
  @font-face {
    font-family: 'MontserratBlack';
    src: url('data:font/ttf;base64,${fontBase64}') format('truetype');
    font-weight: 800;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { background: #06080b; }
  body {
    width: ${W}px; height: ${H}px; overflow: hidden;
    background: radial-gradient(ellipse at 50% 60%, #1a170e 0%, #0b0e13 56%, #06080b 100%);
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    color: #F4F6F8;
    position: relative;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(255,255,255,0.026) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.026) 1px, transparent 1px);
    background-size: 64px 64px;
    mask-image: radial-gradient(circle at 50% 55%, black 25%, transparent 80%);
    -webkit-mask-image: radial-gradient(circle at 50% 55%, black 25%, transparent 80%);
  }
  #stage {
    position: absolute; inset: 0;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
  }
  .title-main {
    font-family: 'MontserratBlack', 'Segoe UI', sans-serif;
    font-size: ${isVert ? 42 : 46}px;
    letter-spacing: 2px;
    text-transform: uppercase;
    text-align: center;
    color: #FFFFFF;
    text-shadow: 0 8px 28px rgba(0,0,0,0.75);
  }
  .glass-card {
    background: linear-gradient(155deg, rgba(24,28,35,0.94) 0%, rgba(14,17,22,0.97) 100%);
    border: 1.5px solid rgba(227,195,95,0.34);
    border-radius: 28px;
    box-shadow: 0 28px 70px rgba(0,0,0,0.78), inset 0 1px 0 rgba(255,255,255,0.08);
    position: relative;
  }
  .pill-badge {
    font-family: 'MontserratBlack', sans-serif;
    background: linear-gradient(135deg, ${cor} 0%, #c89d32 100%);
    color: #0d1014;
    padding: 8px 20px;
    border-radius: 999px;
    font-size: 22px;
    letter-spacing: 1px;
    box-shadow: 0 8px 24px rgba(227,195,95,0.38);
    text-transform: uppercase;
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div id="stage"></div>
<script>
const SPEC = ${specJson};
const W = ${W}, H = ${H}, IS_VERT = ${isVert};
const COR = "${cor}", COR_NEG = "${corNeg}", COR_OK = "${corOk}";

const clamp = (v, a=0, b=1) => Math.max(a, Math.min(b, v));
const expoOut = u => { u = clamp(u); return u >= 0.999 ? 1 : 1 - Math.pow(2, -10 * u); };
const backOut = (u, s=1.55) => { u = clamp(u) - 1; return u * u * ((s + 1) * u + s) + 1; };
const power3Out = u => { u = clamp(u); return 1 - Math.pow(1 - u, 3); };

const stage = document.getElementById("stage");

window.renderAt = function(t) {
  const dur = SPEC.duracao || 4.0;
  const tipo = SPEC.tipo || "dossie_card";

  // Zona útil vertical: no 9:16, legenda interativa fica em y=700 e badge em y=115.
  // Então posicionamos o protagonista visual em torno de y=1180 (abaixo de y=760) para ZERO colisão!
  const centerOffsetY = IS_VERT ? "padding-top: 380px;" : "";

  if (tipo === "triangulacao_mapa") {
    // 3 PONTOS DE TRIANGULAÇÃO NO RADAR
    const labels = SPEC.pontos || ["Ponto 01 • Norte", "Ponto 02 • Centro", "Ponto 03 • Sul"];
    const titulo = SPEC.titulo || "TRIANGULAÇÃO DE PONTOS";
    const sub = SPEC.subtitulo || "ALVO LOCALIZADO";
    const uCard = expoOut(t / 0.45);
    const boxW = IS_VERT ? 920 : 960;
    const boxH = IS_VERT ? 820 : 620;

    // 3 vértices do triângulo
    const pts = [
      { x: boxW * 0.50, y: boxH * 0.20 },
      { x: boxW * 0.20, y: boxH * 0.74 },
      { x: boxW * 0.80, y: boxH * 0.74 },
    ];
    const cx = (pts[0].x + pts[1].x + pts[2].x) / 3;
    const cy = (pts[0].y + pts[1].y + pts[2].y) / 3 + 12;

    const u1 = backOut((t - 0.15) / 0.40);
    const u2 = backOut((t - 0.42) / 0.40);
    const u3 = backOut((t - 0.69) / 0.40);
    const uTri = power3Out((t - 0.95) / 0.55);
    const uTarget = backOut((t - 1.35) / 0.45);
    const pulse = 1 + 0.08 * Math.sin(t * 7.5);
    const perim = 1800;
    const dashOff = perim * (1 - uTri);

    stage.style.cssText = centerOffsetY;
    stage.innerHTML = \`
      <div class="glass-card" style="width:\${boxW}px;height:\${boxH}px;transform:translateY(\${(1-uCard)*36}px) scale(\${0.96+0.04*uCard});opacity:\${uCard};overflow:hidden;">
        <div style="position:absolute;inset:0;background:radial-gradient(circle at \${cx}px \${cy}px, rgba(16,185,129,0.14), transparent 65%);"></div>
        <!-- Anéis de radar -->
        <svg width="\${boxW}" height="\${boxH}" style="position:absolute;inset:0;">
          <defs>
            <filter id="glowG"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
            <filter id="glowR"><feGaussianBlur stdDeviation="8" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
          </defs>
          <circle cx="\${cx}" cy="\${cy}" r="110" fill="none" stroke="rgba(227,195,95,0.12)" stroke-width="1.5" stroke-dasharray="6 6"/>
          <circle cx="\${cx}" cy="\${cy}" r="210" fill="none" stroke="rgba(227,195,95,0.09)" stroke-width="1.5"/>
          <circle cx="\${cx}" cy="\${cy}" r="310" fill="none" stroke="rgba(227,195,95,0.06)" stroke-width="1.5"/>

          <!-- Triângulo conectando os 3 pontos -->
          <polygon points="\${pts[0].x},\${pts[0].y} \${pts[1].x},\${pts[1].y} \${pts[2].x},\${pts[2].y}"
            fill="rgba(227,195,95,\${0.08 * uTri})"
            stroke="\${COR}" stroke-width="4" stroke-linejoin="round"
            stroke-dasharray="\${perim}" stroke-dashoffset="\${dashOff}" filter="url(#glowG)"/>

          <!-- Linhas convergindo ao centro -->
          \${uTarget > 0.01 ? pts.map(p => \`<line x1="\${p.x}" y1="\${p.y}" x2="\${cx}" y2="\${cy}" stroke="rgba(255,69,69,\${0.55*uTarget})" stroke-width="2.2" stroke-dasharray="8 6"/>\`).join("") : ""}

          <!-- Mira central do Covil -->
          \${uTarget > 0.01 ? \`
            <g transform="translate(\${cx},\${cy}) scale(\${uTarget * pulse})" filter="url(#glowR)">
              <circle r="34" fill="rgba(255,69,69,0.20)" stroke="\${COR_NEG}" stroke-width="3"/>
              <circle r="9" fill="\${COR_NEG}"/>
              <line x1="-48" y1="0" x2="-20" y2="0" stroke="\${COR_NEG}" stroke-width="3"/>
              <line x1="20" y1="0" x2="48" y2="0" stroke="\${COR_NEG}" stroke-width="3"/>
              <line x1="0" y1="-48" x2="0" y2="-20" stroke="\${COR_NEG}" stroke-width="3"/>
              <line x1="0" y1="20" x2="0" y2="48" stroke="\${COR_NEG}" stroke-width="3"/>
            </g>\` : ""}
        </svg>

        <!-- Cabeçalho do Radar -->
        <div style="position:absolute;top:26px;left:34px;right:34px;display:flex;justify-content:space-between;align-items:center;">
          <div style="font-family:'MontserratBlack';font-size:26px;letter-spacing:1.5px;color:#fff;">\${titulo}</div>
          <div class="pill-badge" style="font-size:18px;padding:6px 16px;">3 PONTOS</div>
        </div>

        <!-- Os 3 pinos -->
        \${[u1, u2, u3].map((u, i) => u <= 0.02 ? "" : \`
          <div style="position:absolute;left:\${pts[i].x}px;top:\${pts[i].y}px;transform:translate(-50%,-50%) scale(\${u});display:flex;flex-direction:column;align-items:center;gap:8px;">
            <div style="width:54px;height:54px;border-radius:16px;background:#131820;border:3px solid \${COR};box-shadow:0 0 24px rgba(227,195,95,0.55);display:flex;align-items:center;justify-content:center;font-family:'MontserratBlack';font-size:26px;color:\${COR};">
              \${i + 1}
            </div>
            <div style="background:rgba(10,13,18,0.92);border:1px solid rgba(227,195,95,0.4);padding:5px 14px;border-radius:999px;font-size:20px;font-weight:700;white-space:nowrap;color:#F3F4F6;">
              \${labels[i]}
            </div>
          </div>
        \`).join("")}

        <!-- Alerta de Covil Localizado -->
        \${uTarget > 0.05 ? \`
          <div style="position:absolute;bottom:26px;left:50%;transform:translateX(-50%) scale(\${0.9+0.1*uTarget});opacity:\${clamp(uTarget)};background:rgba(255,69,69,0.16);border:1.5px solid \${COR_NEG};padding:10px 26px;border-radius:999px;font-family:'MontserratBlack';font-size:22px;letter-spacing:1.2px;color:#FFDada;white-space:nowrap;box-shadow:0 0 28px rgba(255,69,69,0.35);">
            ● \${sub}
          </div>
        \` : ""}
      </div>
    \`;
  }
  else if (tipo === "card_checklist" || tipo === "dossie_card") {
    const itens = SPEC.itens || [];
    const titulo = SPEC.titulo || "DOSSIÊ CONFIDENCIAL";
    const selo = SPEC.selo || "";
    const uCard = expoOut(t / 0.42);
    const cardW = IS_VERT ? 920 : 880;

    stage.style.cssText = centerOffsetY;
    stage.innerHTML = \`
      <div class="glass-card" style="width:\${cardW}px;padding:46px 44px 40px;transform:translateY(\${(1-uCard)*42}px) scale(\${0.95+0.05*uCard});opacity:\${uCard};">
        \${selo ? \`<div class="pill-badge" style="position:absolute;top:-22px;right:34px;transform:scale(\${backOut((t-0.14)/0.38)});">\${selo}</div>\` : ""}
        <div style="display:flex;align-items:center;gap:16px;margin-bottom:30px;border-bottom:1px solid rgba(255,255,255,0.09);padding-bottom:22px;">
          <div style="width:14px;height:38px;border-radius:6px;background:\${COR};box-shadow:0 0 18px \${COR};"></div>
          <div style="font-family:'MontserratBlack';font-size:34px;letter-spacing:1.2px;color:#FFF;">\${titulo}</div>
        </div>
        <div style="display:flex;flex-direction:column;gap:20px;">
          \${itens.map((it, idx) => {
            const u = expoOut((t - 0.22 - idx * 0.16) / 0.42);
            const ok = typeof it === "object" ? (it.ok !== false) : true;
            const txt = typeof it === "object" ? it.texto : String(it);
            const det = (typeof it === "object" && it.detalhe) ? it.detalhe : "";
            const badgeBg = ok ? "rgba(227,195,95,0.18)" : "rgba(255,69,69,0.18)";
            const badgeCol = ok ? COR : COR_NEG;
            const iconSvg = ok
              ? \`<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="\${badgeCol}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>\`
              : \`<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="\${badgeCol}" stroke-width="3.2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>\`;
            return \`
              <div style="display:flex;align-items:center;gap:20px;background:rgba(255,255,255,0.035);border:1px solid rgba(255,255,255,0.07);padding:20px 24px;border-radius:20px;transform:translateX(\${(1-u)*34}px);opacity:\${u};">
                <div style="width:48px;height:48px;border-radius:14px;background:\${badgeBg};border:1.5px solid \${badgeCol};display:flex;align-items:center;justify-content:center;flex-shrink:0;">
                  \${iconSvg}
                </div>
                <div style="display:flex;flex-direction:column;gap:3px;">
                  <div style="font-size:27px;font-weight:700;color:#F8FAFC;line-height:1.2;">\${txt}</div>
                  \${det ? \`<div style="font-size:19px;color:#94A3B8;font-weight:500;">\${det}</div>\` : ""}
                </div>
              </div>
            \`;
          }).join("")}
        </div>
      </div>
    \`;
  }
  else if (tipo === "timeline_passos") {
    const passos = SPEC.passos || ["1", "2", "3"];
    const n = passos.length;
    const ativo = SPEC.ativo_idx !== undefined ? SPEC.ativo_idx : Math.min(n - 1, Math.floor(t / Math.max(0.4, dur / n)));
    const titulo = SPEC.titulo || "";
    const uLine = power3Out(t / (dur * 0.72));
    const cardW = IS_VERT ? 940 : 1280;

    stage.style.cssText = centerOffsetY;
    stage.innerHTML = \`
      <div class="glass-card" style="width:\${cardW}px;padding:48px 42px;display:flex;flex-direction:column;gap:42px;align-items:center;">
        \${titulo ? \`<div class="title-main" style="font-size:32px;">\${titulo}</div>\` : ""}
        <div style="position:relative;width:100%;display:flex;justify-content:space-between;align-items:flex-start;padding:0 24px;">
          <div style="position:absolute;left:64px;right:64px;top:36px;height:6px;background:rgba(255,255,255,0.10);border-radius:4px;"></div>
          <div style="position:absolute;left:64px;width:calc((100% - 128px) * \${uLine});top:36px;height:6px;background:\${COR};border-radius:4px;box-shadow:0 0 18px \${COR};"></div>
          \${passos.map((p, i) => {
            const u = backOut((t - i * 0.12) / 0.42);
            const isAct = i === ativo;
            const isDone = i <= ativo;
            return \`
              <div style="position:relative;z-index:2;display:flex;flex-direction:column;align-items:center;gap:14px;transform:scale(\${u});width:\${Math.floor(100/n)}%;">
                <div style="width:76px;height:76px;border-radius:22px;background:\${isAct ? COR : (isDone ? '#1c2420' : '#14181f')};border:2.5px solid \${isDone ? COR : 'rgba(255,255,255,0.18)'};box-shadow:\${isAct ? '0 0 34px rgba(227,195,95,0.75)' : 'none'};display:flex;align-items:center;justify-content:center;font-family:'MontserratBlack';font-size:32px;color:\${isAct ? '#0d1014' : '#fff'};">
                  \${i + 1}
                </div>
                <div style="font-size:22px;font-weight:700;text-align:center;color:\${isDone ? '#F8FAFC' : '#64748B'};">\${p}</div>
              </div>
            \`;
          }).join("")}
        </div>
      </div>
    \`;
  }
  else if (tipo === "barras_comparativas") {
    const barras = SPEC.barras || [];
    const titulo = SPEC.titulo || "COMPARATIVO";
    const cardW = IS_VERT ? 900 : 840;

    stage.style.cssText = centerOffsetY;
    stage.innerHTML = \`
      <div class="glass-card" style="width:\${cardW}px;padding:44px;">
        <div class="title-main" style="font-size:30px;margin-bottom:36px;">\${titulo}</div>
        <div style="display:flex;justify-content:space-around;align-items:flex-end;height:360px;padding-top:40px;">
          \${barras.map((b, i) => {
            const u = expoOut((t - 0.15 - i * 0.16) / 0.65);
            const val = (b.valor || 0.5) * u;
            const col = b.positivo === false ? COR_NEG : COR;
            const pct = b.rotulo_topo || (Math.round(val * 100) + "%");
            return \`
              <div style="display:flex;flex-direction:column;align-items:center;gap:14px;">
                <div style="font-family:'MontserratBlack';font-size:28px;color:\${col};">\${pct}</div>
                <div style="width:124px;height:260px;background:rgba(255,255,255,0.06);border-radius:22px;display:flex;align-items:flex-end;overflow:hidden;border:1px solid rgba(255,255,255,0.09);">
                  <div style="width:100%;height:\${Math.max(8, val*100)}%;background:linear-gradient(180deg, \${col} 0%, rgba(20,24,30,0.4) 140%);border-radius:20px;box-shadow:0 0 28px \${col};"></div>
                </div>
                <div style="font-size:23px;font-weight:700;color:#E2E8F0;">\${b.nome}</div>
              </div>
            \`;
          }).join("")}
        </div>
      </div>
    \`;
  }
  else if (tipo === "cta_comentario") {
    const texto = SPEC.texto || "Qual parte desse vídeo mais te surpreendeu?";
    const handle = SPEC.handle || "@seucanal";
    const iniciais = SPEC.iniciais || "TK";
    const subtitulo = SPEC.subtitulo || "Deixe sua opinião nos comentários";
    const badge = SPEC.badge || "COMENTE";
    const uIn = expoOut(t / 0.40);
    const chars = Math.max(0, Math.min(texto.length, Math.floor((t - 0.30) * 24)));
    const tFim = 0.30 + texto.length / 24 + 0.18;
    const clicou = t >= tFim;
    const mola = (t >= tFim && t < tFim + 0.14) ? 0.91 : 1.0;
    const cursor = (chars < texto.length && Math.floor(t * 4) % 2 === 0) ? '<span style="color:'+COR+'">|</span>' : '';
    const cardW = IS_VERT ? 920 : 940;

    stage.style.cssText = centerOffsetY;
    stage.innerHTML = \`
      <div class="glass-card" style="width:\${cardW}px;padding:38px 42px;transform:translateY(\${(1-uIn)*38}px);opacity:\${uIn};">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:22px;">
          <div style="display:flex;align-items:center;gap:14px;">
            <div style="width:46px;height:46px;border-radius:50%;background:linear-gradient(135deg,#10B981,\${COR});display:flex;align-items:center;justify-content:center;font-family:'MontserratBlack';font-size:20px;color:#0b0f14;">\${iniciais}</div>
            <div>
              <div style="font-weight:800;font-size:22px;color:#FFF;">\${handle}</div>
              <div style="font-size:17px;color:#94A3B8;">\${subtitulo}</div>
            </div>
          </div>
          <div class="pill-badge" style="font-size:17px;padding:6px 14px;">\${badge}</div>
        </div>
        <div style="background:rgba(9,12,16,0.88);border:1.5px solid rgba(255,255,255,0.12);border-radius:18px;padding:22px 26px;min-height:84px;display:flex;align-items:center;font-size:28px;font-weight:600;color:#F8FAFC;">
          <span>\${texto.slice(0, chars)}\${cursor}</span>
        </div>
        <div style="display:flex;justify-content:flex-end;margin-top:22px;">
          <div style="transform:scale(\${mola});background:\${clicou ? COR : 'rgba(255,255,255,0.10)'};color:\${clicou ? '#0d1014' : '#CBD5E1'};font-family:'MontserratBlack';font-size:21px;padding:13px 30px;border-radius:14px;box-shadow:\${clicou ? '0 0 28px rgba(227,195,95,0.6)' : 'none'};">
            \${clicou ? '✓ Comentado!' : 'Comentar'}
          </div>
        </div>
      </div>
    \`;
  }
};
window.renderAt(0);
</script>
</body>
</html>`;
}

async function main() {
  const specFile = process.argv[2];
  const outMp4 = process.argv[3];
  const ffmpegBin = process.argv[4] || "ffmpeg";
  const spec = JSON.parse(fs.readFileSync(specFile, "utf-8"));

  const W = spec.largura || 1080;
  const H = spec.altura || 1920;
  const fps = spec.fps || 30;
  const dur = spec.duracao || 4.0;
  const totalFrames = Math.max(10, Math.round(dur * fps));

  const tmpHtml = specFile + ".render.html";
  fs.writeFileSync(tmpHtml, buildHtml(spec), "utf-8");

  const browserPath = findBrowser();
  const userDataDir = path.join(path.dirname(specFile), ".chrome_motion_" + process.pid);
  const chrome = spawn(browserPath, [
    "--headless=new",
    "--disable-gpu",
    "--no-first-run",
    "--no-default-browser-check",
    "--hide-scrollbars",
    `--user-data-dir=${userDataDir}`,
    `--window-size=${W},${H}`,
    "--remote-debugging-port=0",
    "about:blank",
  ], { stdio: ["ignore", "ignore", "pipe"] });

  const wsUrl = await new Promise((resolve, reject) => {
    let buf = "";
    const timer = setTimeout(() => reject(new Error("Timeout iniciando Chrome headless")), 12000);
    chrome.stderr.on("data", chunk => {
      buf += chunk.toString();
      const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) {
        clearTimeout(timer);
        resolve(m[1]);
      }
    });
    chrome.on("exit", code => reject(new Error("Chrome fechou cedo: " + code)));
  });

  // Descobre ws da aba via /json/list
  const httpBase = wsUrl.replace(/^ws:/, "http:").replace(/\/devtools\/browser\/.*$/, "");
  const pages = await (await fetch(`${httpBase}/json/list`)).json();
  const pageWsUrl = pages.find(p => p.type === "page").webSocketDebuggerUrl;

  const ws = new WebSocket(pageWsUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let seq = 1;
  const pending = new Map();
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? rej(new Error(JSON.stringify(msg.error))) : res(msg.result);
    }
  };
  const send = (method, params = {}) => new Promise((res, rej) => {
    const id = seq++;
    pending.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method, params }));
  });

  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  const fileUrl = "file:///" + path.resolve(tmpHtml).replace(/\\/g, "/");
  await send("Page.navigate", { url: fileUrl });
  await new Promise(r => setTimeout(r, 220));
  await send("Runtime.evaluate", { expression: "document.fonts.ready", awaitPromise: true });

  const ff = spawn(ffmpegBin, [
    "-y", "-loglevel", "error",
    "-f", "image2pipe", "-vcodec", "mjpeg", "-r", String(fps), "-i", "-",
    "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "15",
    outMp4,
  ], { stdio: ["pipe", "inherit", "inherit"] });

  for (let fi = 0; fi < totalFrames; fi++) {
    const t = fi / fps;
    await send("Runtime.evaluate", { expression: `window.renderAt(${t.toFixed(5)})` });
    const shot = await send("Page.captureScreenshot", { format: "jpeg", quality: 96, optimizeForSpeed: true });
    ff.stdin.write(Buffer.from(shot.data, "base64"));
  }

  ff.stdin.end();
  await new Promise((res, rej) => ff.on("close", c => c === 0 ? res() : rej(new Error("FFmpeg exit " + c))));

  ws.close();
  chrome.kill();
  try { fs.unlinkSync(tmpHtml); } catch {}
  try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {}
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
