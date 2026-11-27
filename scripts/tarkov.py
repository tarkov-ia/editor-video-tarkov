#!/usr/bin/env python3
"""CLI unificado da skill editor-video-tarkov (v2 — Multi-Formato 9:16 & 16:9, Motion & Câmeras Inteligentes).

Suporta:
- Formatos verticais (TikTok/Reels/Shorts 1080x1920) e horizontais (YouTube 1920x1080).
- 8 layouts de câmera/tela dividida: split, split_50_50, react_pip, explicativo_cam_card,
  wide_frame, full_aim (+ trava_rosto YuNet), polaroid e motion (+ overlay_motion).
- 4 estilos de legenda interativa: seletiva, interativa_pop, pilula_ativa e enfase_youtube (glow neon).
- Transições direcionais (whip_pan_h, whip_pan_v, zoom_warp) e motions procedurais (gerar-motion).
- Mixagem com ducking, blocos sem música, SFX alinhados pelo pico e master EBU R128 (-14 LUFS).
"""
import argparse
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
PERFIS_DIR = SKILL_DIR / "perfis"
CASA_TARKOV = Path(os.environ.get("EDITOR_TARKOV_HOME", Path.home() / ".editor-video-tarkov"))
VENV = CASA_TARKOV / "ambiente"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
YUNET = CASA_TARKOV / "modelos" / "face_detection_yunet_2023mar.onnx"
FONTES_LOCAIS = SKILL_DIR / "fontes"


def _bootstrap():
    for f in (sys.stdout, sys.stderr):
        try:
            f.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if "instalar" not in sys.argv[1:2] and VENV_PY.exists() and Path(sys.prefix).resolve() != VENV.resolve():
        os.execv(str(VENV_PY), [str(VENV_PY), __file__, *sys.argv[1:]])
    try:
        import certifi
        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
        os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
    except ImportError:
        pass
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        try:
            import static_ffmpeg
            static_ffmpeg.add_paths(weak=True)
        except Exception:
            pass


sys.path.insert(0, str(SCRIPTS_DIR))


def ler_json(caminho: Path, padrao=None):
    try:
        t = Path(caminho).read_text(encoding="utf-8", errors="ignore").strip()
        t = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", t)
        return json.loads(t)
    except Exception:
        return padrao


def gravar_json(caminho: Path, dados) -> None:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def carregar_perfil(nome_ou_caminho: str = "padrao_vertical", formato_override: str | None = None) -> dict:
    if formato_override == "16:9" and nome_ou_caminho == "padrao_vertical":
        nome_ou_caminho = "padrao_youtube"
    p = Path(nome_ou_caminho)
    if p.exists():
        return ler_json(p, {})
    arq = PERFIS_DIR / f"{nome_ou_caminho}.json"
    if not arq.exists():
        sys.exit(f"Perfil '{nome_ou_caminho}' não encontrado em {PERFIS_DIR}")
    return ler_json(arq, {})


def ytdlp_cmd() -> list[str]:
    exe = Path(sys.executable).parent / ("yt-dlp.exe" if os.name == "nt" else "yt-dlp")
    cmd = [str(exe)] if exe.exists() else [sys.executable, "-m", "yt_dlp"]
    deno = Path(sys.executable).parent / ("deno.exe" if os.name == "nt" else "deno")
    if deno.exists():
        cmd += ["--js-runtimes", f"deno:{deno}"]
    elif shutil.which("deno") or shutil.which("node"):
        cmd += ["--js-runtimes", "deno" if shutil.which("deno") else "node"]
    return cmd


def par(v: float) -> int:
    return max(2, int(round(v)) // 2 * 2)


def _resolver_caminho(base_dir: Path, p_str: str) -> Path:
    p = Path(p_str)
    return p if p.is_absolute() else (base_dir / p).resolve()


# ================================================================ 1. STATUS DO PROJETO (_TARKOV/projeto.json)
def cmd_status(a):
    pasta = Path(a.pasta).resolve()
    tk_dir = pasta / "_TARKOV"
    arq = tk_dir / "projeto.json"
    est = ler_json(arq)
    if est is None:
        if not (a.set or a.etapa or a.pendencia or a.iniciar):
            print(f"Sem _TARKOV/projeto.json em {pasta}. Use '--iniciar <nome>' para criar.")
            return
        est = {
            "projeto": a.iniciar or pasta.name,
            "perfil": a.perfil or "padrao_vertical",
            "atualizado_em": datetime.now().isoformat(timespec="seconds"),
            "etapas": {"briefing": "concluido", "fontes": "pendente", "plano": "pendente", "render": "pendente", "qa": "pendente"},
            "versao_render": 0,
            "pendencias": [],
        }
    if a.etapa:
        for par_et in a.etapa:
            if "=" in par_et:
                k, v = par_et.split("=", 1)
                est.setdefault("etapas", {})[k.strip()] = v.strip()
    if a.set:
        k, v = a.set
        est[k] = v
    if a.pendencia:
        et, txt = a.pendencia
        pid = f"p{len(est.setdefault('pendencias', [])) + 1:02d}"
        est["pendencias"].append({"id": pid, "etapa": et, "texto": txt, "resolvida": False})
    if a.resolver:
        for p in est.get("pendencias", []):
            if p["id"] == a.resolver:
                p["resolvida"] = True
    if a.set or a.etapa or a.pendencia or a.resolver or a.iniciar:
        est["atualizado_em"] = datetime.now().isoformat(timespec="seconds")
        gravar_json(arq, est)

    abertas = [p for p in est.get("pendencias", []) if not p.get("resolvida")]
    print(f"Projeto: {est.get('projeto')}  |  Perfil: {est.get('perfil')}  |  Render atual: v{est.get('versao_render', 0):02d}")
    print("Etapas : " + " · ".join(f"{k}={v}" for k, v in est.get("etapas", {}).items()))
    if abertas:
        print("Pendências abertas:")
        for p in abertas:
            print(f"  - [{p['id']}] ({p['etapa']}) {p['texto']}")
    else:
        print("Pendências abertas: nenhuma")


# ================================================================ 2. ESCUTAR LIVE (radar de picos de áudio, autônomo)
def cmd_escutar_live(a):
    """Baixa só o áudio (yt-dlp), mede energia RMS por janela e lista os momentos mais altos em candidatos.txt."""
    import numpy as np
    out_dir = Path(a.saida).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    wav = out_dir / "audio_live.wav"
    bruto = out_dir / "audio_live_bruto"
    cmd = ytdlp_cmd() + ["-N", "8", "-f", "ba/b", "--no-playlist", "--no-warnings", "-o", str(bruto) + ".%(ext)s", a.url]
    print("Baixando áudio da fonte...")
    subprocess.run(cmd, check=True)
    achados = [p for p in out_dir.glob("audio_live_bruto.*")]
    if not achados:
        sys.exit("Falha ao baixar o áudio.")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(achados[0]), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)], check=True)
    for p in achados:
        p.unlink(missing_ok=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    sr, jan = 16000, 16000 * a.janela
    n = len(x) // jan
    if n < 2:
        sys.exit("Áudio curto demais para análise.")
    rms = np.array([float(np.sqrt(np.mean(x[i * jan:(i + 1) * jan] ** 2)) + 1e-9) for i in range(n)])
    db = 20 * np.log10(rms)
    base = float(np.median(db))
    ordem = np.argsort(-(db - base))
    escolhidos = []
    for idx in ordem:
        t = int(idx) * a.janela
        if all(abs(t - u) >= a.distancia for u, _ in escolhidos):
            escolhidos.append((t, float(db[idx] - base)))
        if len(escolhidos) >= a.trechos:
            break
    escolhidos.sort()
    linhas = [f"[{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}] ALTO +{d:.1f} dB acima da média" for t, d in escolhidos]
    (out_dir / "candidatos.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    print(f"\nSalvo em {out_dir / 'candidatos.txt'}")


# ================================================================ 2b. INSTALAR AMBIENTE PORTÁTIL
def cmd_instalar(a):
    import urllib.request
    CASA_TARKOV.mkdir(parents=True, exist_ok=True)
    if not VENV_PY.exists():
        print(f"Criando ambiente Python em {VENV} ...")
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    pip = [str(VENV_PY), "-m", "pip"]
    subprocess.run(pip + ["install", "--upgrade", "pip", "-q"], check=True)
    pacotes = ["faster-whisper", "opencv-python-headless", "numpy", "edge-tts", "yt-dlp", "static-ffmpeg", "certifi"]
    print("Instalando dependências: " + ", ".join(pacotes))
    subprocess.run(pip + ["install", "-q", *pacotes], check=True)
    subprocess.run([str(VENV_PY), "-c", "import static_ffmpeg; static_ffmpeg.add_paths()"], check=False)
    if not YUNET.exists():
        YUNET.parent.mkdir(parents=True, exist_ok=True)
        url = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
        print("Baixando modelo de rosto YuNet ...")
        urllib.request.urlretrieve(url, str(YUNET))
    node = shutil.which("node")
    chrome = None
    for c in ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
              "C:/Program Files/Microsoft/Edge/Application/msedge.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]:
        if Path(c).exists():
            chrome = c
            break
    chrome = chrome or shutil.which("google-chrome") or shutil.which("chromium")
    print("\n=== Resumo da instalação ===")
    print(f"  Python venv : OK ({VENV})")
    print(f"  YuNet       : {'OK' if YUNET.exists() else 'FALTANDO'}")
    print(f"  Node.js     : {node or 'NÃO ENCONTRADO (instale Node 20+ para motions HTML5)'}")
    print(f"  Chrome/Edge : {chrome or 'NÃO ENCONTRADO (instale para motions HTML5)'}")
    print("Pronto! Teste: python scripts/tarkov.py --help")


# ================================================================ 3. BAIXAR FONTE EM 1080p REAL
def cmd_baixar_hd(a):
    out = Path(a.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    h = a.max_altura
    fmt = f"bv*[height<={h}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={h}]+ba/b[height<={h}]/b"
    if a.inicio is not None and a.fim is not None:
        cmd = ytdlp_cmd() + [
            "-N", "8", "-f", fmt, "--no-playlist", "--no-warnings",
            "--download-sections", f"*{a.inicio:.2f}-{a.fim:.2f}",
            "--force-keyframes-at-cuts", "--merge-output-format", "mp4",
            "-o", str(out), a.url,
        ]
    else:
        cmd = ytdlp_cmd() + [
            "-N", "8", "-f", fmt, "--no-playlist", "--no-warnings",
            "--merge-output-format", "mp4", "-o", str(out), a.url,
        ]
    print(f"Baixando fonte <= {h}p -> {out}")
    subprocess.run(cmd, check=True)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate", "-show_entries", "format=duration",
         "-of", "json", str(out)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(probe.stdout)
    st = info["streams"][0]
    dur = float(info["format"]["duration"])
    print(f"OK: {st['width']}x{st['height']} @ {st['r_frame_rate']} fps | {dur:.2f}s | {out.stat().st_size // 1024} KB")


# ================================================================ 4. FOLHA-GUIA COM CAIXA CIANO 9:16
def cmd_folha_guia(a):
    import cv2
    import numpy as np
    vid = Path(a.video).resolve()
    out = Path(a.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(vid)],
        capture_output=True, text=True, check=True,
    )
    dur = float(r.stdout.strip())
    s0 = a.inicio if a.inicio is not None else 0.0
    s1 = min(dur, a.fim) if a.fim is not None else dur
    passo = a.passo if a.passo > 0 else max(1.0, round((s1 - s0) / 24.0, 1))

    tw, th = 384, 216
    box_w = int(round(th * 9.0 / 16.0))
    bx0 = (tw - box_w) // 2

    cap = cv2.VideoCapture(str(vid))
    thumbs = []
    t = s0
    idx = 0
    while t < s1 - 0.05 and idx < a.max_quadros:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
        ok, frame = cap.read()
        if not ok:
            break
        im = cv2.resize(frame, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(im, (bx0, 0), (bx0 + box_w, th - 1), (255, 255, 0), 2)
        cv2.line(im, (tw // 4, 0), (tw // 4, th), (120, 120, 0), 1)
        cv2.line(im, (3 * tw // 4, 0), (3 * tw // 4, th), (120, 120, 0), 1)
        cv2.rectangle(im, (4, 4), (146, 30), (0, 0, 0), -1)
        cv2.putText(im, f"#{idx:02d}  {t:6.1f}s", (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (0, 255, 255), 2, cv2.LINE_AA)
        thumbs.append(im)
        t += passo
        idx += 1
    cap.release()
    if not thumbs:
        sys.exit("Nenhum quadro lido do vídeo.")
    cols = a.colunas
    while len(thumbs) % cols:
        thumbs.append(np.zeros((th, tw, 3), dtype=np.uint8))
    grid = np.vstack([np.hstack(thumbs[r_i * cols:(r_i + 1) * cols]) for r_i in range(len(thumbs) // cols)])
    cv2.imwrite(str(out), grid, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"Folha-guia gerada ({idx} quadros, caixa ciano = corte 9:16 central x_p=0.50): {out}")


# ================================================================ 5. DETECTOR DE WEBCAM / ROSTO (OLHOS A 35%)
def detectar_webcam(video_path: Path, cam_h: int = 700, largura_out: int = 1080, olhos_pct: float = 0.35):
    """Detecta caixinha de webcam (ou rosto principal) alinhando os olhos em `olhos_pct` da altura do quadro."""
    import cv2
    import numpy as np
    if not YUNET.exists():
        return None
    cap = cv2.VideoCapture(str(video_path))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    esc = 960.0 / max(1, W)
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (960, int(H * esc)), 0.75)
    caixas, quadros = [], []
    for k in range(14):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (k + 0.5) / 14))
        ok, q = cap.read()
        if not ok:
            continue
        quadros.append(q)
        _, rostos = det.detect(cv2.resize(q, (960, int(H * esc))))
        for r in (rostos if rostos is not None else []):
            if r[14] >= 0.75 and r[3] / esc > H * 0.045:
                caixas.append([v / esc for v in r[:4]])
    cap.release()
    if len(caixas) < 3:
        return {"video_w": W, "video_h": H, "encontrada": False}
    c = np.array(caixas)
    centros = c[:, :2] + c[:, 2:] / 2.0
    med = np.median(centros, axis=0)
    perto = c[np.linalg.norm(centros - med, axis=1) < W * 0.12]
    if len(perto) < 3:
        perto = c
    rosto = np.median(perto, axis=0)
    fx, fy, fw, fh = [float(v) for v in rosto]
    eh_tela_cheia = (fh > H * 0.24)

    bx0, by0, bx1, by1 = 0, 0, W, H
    if not eh_tela_cheia:
        sx0, sx1 = max(0, int(fx - 2 * fw)), min(W, int(fx + 3 * fw))
        sy0, sy1 = max(0, int(fy - 1.5 * fh)), min(H, int(fy + 2.5 * fh))
        ry0, ry1 = max(0, int(fy) - sy0), min(sy1 - sy0, int(fy + fh) - sy0)
        rx0_h, rx1_h = max(0, int(fx) - sx0), min(sx1 - sx0, int(fx + fw) - sx0)
        if len(quadros) >= 3 and ry1 > ry0 and rx1_h > rx0_h:
            med_roi = np.median([q[sy0:sy1, sx0:sx1] for q in quadros], axis=0).astype(np.float32)
            gx = np.abs(np.diff(med_roi[ry0:ry1, :], axis=1)).mean(axis=(0, 2))
            gy = np.abs(np.diff(med_roi[:, rx0_h:rx1_h], axis=0)).mean(axis=(1, 2))
            lx1, rx0 = max(0, int(fx) - sx0), max(0, int(fx + fw) - sx0)
            ty1, by_s = max(0, int(fy) - sy0), max(0, int(fy + fh) - sy0)
            cbx0 = sx0 + int(np.argmax(gx[:lx1])) + 6 if lx1 > 0 and gx[:lx1].max() >= 15.0 else 0
            cbx1 = sx0 + rx0 + int(np.argmax(gx[rx0:])) - 6 if rx0 < len(gx) and gx[rx0:].max() >= 15.0 else W
            cby0 = sy0 + int(np.argmax(gy[:ty1])) + 6 if ty1 > 0 and gy[:ty1].max() >= 15.0 else 0
            cby1 = sy0 + by_s + int(np.argmax(gy[by_s:])) - 6 if by_s < len(gy) and gy[by_s:].max() >= 15.0 else H
            if cbx1 - cbx0 >= 160 and cby1 - cby0 >= 110:
                bx0, by0, bx1, by1 = cbx0, cby0, cbx1, cby1

    bw, bh = bx1 - bx0, by1 - by0
    if not eh_tela_cheia and by1 < H and fy + fh < by1 - int(bh * 0.14):
        by1 -= int(bh * 0.14)
        bh = by1 - by0

    cw = min(bw, max(fw * 3.0, 200.0))
    ch = cw * cam_h / largura_out
    if ch > bh:
        ch = bh
        cw = ch * largura_out / cam_h
        if cw > bw:
            cw = bw
            ch = cw * cam_h / largura_out
    # Olhos ficam ~38% abaixo de fy; posiciona para cair exatamente em olhos_pct (35%) de ch!
    eye_y = fy + fh * 0.38
    cx = min(max(fx + fw / 2.0 - cw / 2.0, bx0), bx1 - cw)
    cy = min(max(eye_y - ch * olhos_pct, by0), by1 - ch)
    return {
        "video_w": W, "video_h": H,
        "encontrada": not eh_tela_cheia,
        "rosto_tela_cheia": eh_tela_cheia,
        "cam_crop": [par(cw), par(ch), par(cx), par(cy)],
        "moldura_detectada": [int(bx0), int(by0), int(bx1), int(by1)],
        "rosto": [round(fx, 1), round(fy, 1), round(fw, 1), round(fh, 1)],
    }


def cmd_achar_cam(a):
    perfil = carregar_perfil(a.perfil)
    res = detectar_webcam(
        Path(a.video).resolve(),
        cam_h=perfil["layout"]["cam_h"],
        largura_out=perfil["video"]["largura"],
        olhos_pct=perfil["layout"].get("olhos_altura_pct", 0.35),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


# ================================================================ 6. NARRAÇÃO NEURAL + ORTOGRAFIA FIEL AO ROTEIRO
def _alinhar_ortografia_roteiro(meta_frases: list[dict], palavras_wh: list[dict]) -> list[dict]:
    """Preserva 100% da grafia original do roteiro (nomes próprios em inglês, siglas) usando os tempos do Whisper."""
    import difflib
    import unicodedata

    def norm(s: str) -> str:
        t = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z0-9]", "", t)

    saida = []
    for mf in meta_frases:
        s_ini, s_fim = float(mf["inicio"]), float(mf["fim_fala"])
        gt_tokens = [tok for tok in mf["texto"].split() if tok.strip()]
        if not gt_tokens:
            continue
        wh_sub = [w for w in palavras_wh if w["fim"] > s_ini + 0.02 and w["inicio"] < s_fim + 0.08]
        if not wh_sub:
            passo = (s_fim - s_ini) / len(gt_tokens)
            for idx, tok in enumerate(gt_tokens):
                saida.append({"inicio": round(s_ini + idx * passo, 3), "fim": round(s_ini + (idx + 1) * passo, 3), "palavra": tok})
            continue

        sm = difflib.SequenceMatcher(None, [norm(x) for x in gt_tokens], [norm(w["palavra"]) for w in wh_sub])
        tempos = [None] * len(gt_tokens)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for k in range(i2 - i1):
                    tempos[i1 + k] = (wh_sub[j1 + k]["inicio"], wh_sub[j1 + k]["fim"])
            elif j2 > j1 and i2 > i1:
                t0, t1 = wh_sub[j1]["inicio"], wh_sub[j2 - 1]["fim"]
                passo = max(0.04, (t1 - t0) / (i2 - i1))
                for k in range(i2 - i1):
                    tempos[i1 + k] = (round(t0 + k * passo, 3), round(t0 + (k + 1) * passo, 3))

        # Preenche eventuais palavras sem par direto interpolando entre vizinhas
        for idx in range(len(gt_tokens)):
            if tempos[idx] is None:
                t_ant = tempos[idx - 1][1] if idx > 0 and tempos[idx - 1] else s_ini
                prox_i = next((p for p in range(idx + 1, len(gt_tokens)) if tempos[p] is not None), None)
                t_dep = tempos[prox_i][0] if prox_i is not None else s_fim
                span_n = (prox_i - idx) if prox_i is not None else (len(gt_tokens) - idx)
                passo = max(0.04, (t_dep - t_ant) / max(1, span_n))
                tempos[idx] = (round(t_ant, 3), round(t_ant + passo, 3))
            saida.append({"inicio": tempos[idx][0], "fim": tempos[idx][1], "palavra": gt_tokens[idx]})
    return saida


def cmd_narrar(a):
    import edge_tts
    import numpy as np
    from audio_synth import SR, write_wav
    from faster_whisper import WhisperModel

    cfg = ler_json(Path(a.roteiro).resolve())
    if not cfg or "frases" not in cfg:
        sys.exit("JSON de roteiro inválido. Esperado: {'frases': [{'id': 'f01', 'texto': '...'}], 'loop': true}")
    perfil = carregar_perfil(cfg.get("perfil", a.perfil))
    ncfg = perfil["narracao"]
    voz = cfg.get("voz", ncfg["voz"])
    vel = cfg.get("velocidade", ncfg["velocidade"])
    pitch = cfg.get("pitch", ncfg["pitch"])
    loop = bool(cfg.get("loop", True))

    out_dir = Path(a.output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    partes_pcm, meta_frases = [], []
    cur_t = 0.0

    async def _gerar_todas():
        for idx, item in enumerate(cfg["frases"]):
            mp3 = out_dir / f"f_{idx:02d}.mp3"
            await edge_tts.Communicate(item["texto"], voice=voz, rate=vel, pitch=pitch).save(str(mp3))

    asyncio.run(_gerar_todas())

    for idx, item in enumerate(cfg["frases"]):
        mp3 = out_dir / f"f_{idx:02d}.mp3"
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(mp3), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
            capture_output=True, check=True,
        )
        arr = np.frombuffer(r.stdout, dtype=np.float32).copy()
        if len(arr) % 2:
            arr = arr[:-1]
        st = arr.reshape(-1, 2)
        mono = np.abs(st).mean(axis=1)
        ativos = np.where(mono > 0.008)[0]
        if len(ativos) > 0:
            st = st[max(0, int(ativos[0]) - int(0.02 * SR)):min(len(st), int(ativos[-1]) + int(0.03 * SR))]
        eh_ultima = (idx == len(cfg["frases"]) - 1)
        pausa = float(item.get("pausa_depois", ncfg["cauda_loop_s"] if (eh_ultima and loop) else ncfg["pausa_padrao_s"]))
        sil = np.zeros((int(round(pausa * SR)), 2), dtype=np.float32)
        bloco = np.vstack([st, sil]) if len(sil) else st
        dur_fala, dur_bloco = len(st) / SR, len(bloco) / SR
        meta_frases.append({
            "id": item.get("id", f"f{idx+1:02d}"),
            "texto": item["texto"],
            "inicio": round(cur_t, 3),
            "fim_fala": round(cur_t + dur_fala, 3),
            "fim_bloco": round(cur_t + dur_bloco, 3),
        })
        cur_t += dur_bloco
        partes_pcm.append(bloco)

    raw_wav = out_dir / "narr_raw.wav"
    studio_wav = out_dir / "narr_studio.wav"
    write_wav(raw_wav, np.concatenate(partes_pcm, axis=0))
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_wav),
        "-af", "highpass=f=80,equalizer=f=135:width_type=o:width=1.2:g=2.4,equalizer=f=3800:width_type=o:width=1.4:g=2.0,acompressor=threshold=-19dB:ratio=3:attack=7:release=120:makeup=2.5dB",
        "-ar", str(SR), "-ac", "2", str(studio_wav),
    ], check=True)

    r16 = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(studio_wav), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        capture_output=True, check=True,
    )
    a16 = np.frombuffer(r16.stdout, dtype=np.int16).copy().astype(np.float32) / 32768.0
    wm = WhisperModel(a.modelo_whisper, device="cpu", compute_type="int8")
    segs, _ = wm.transcribe(a16, language="pt", word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    palavras_brutas = [
        {"inicio": round(w.start, 3), "fim": round(w.end, 3), "palavra": w.word.strip()}
        for s in segs for w in (s.words or []) if w.word.strip()
    ]
    alertas = []
    for mf in meta_frases:
        if not [w for w in palavras_brutas if w["fim"] > mf["inicio"] + 0.05 and w["inicio"] < mf["fim_fala"] - 0.05]:
            alertas.append(f"ALERTA: Whisper engoliu a frase {mf['id']} ({mf['inicio']}–{mf['fim_fala']}s): '{mf['texto']}'")
    palavras = _alinhar_ortografia_roteiro(meta_frases, palavras_brutas)

    resumo = {
        "duracao_total": round(cur_t, 3), "loop": loop, "arquivo_audio": str(studio_wav),
        "frases": meta_frases, "palavras": palavras, "alertas_whisper": alertas,
    }
    gravar_json(out_dir / "narr_meta.json", resumo)
    print(f"Narração pronta: {studio_wav} ({cur_t:.3f}s, {len(palavras)} palavras)")
    for al in alertas:
        print("  " + al)


# ================================================================ 6B. PREPARAR VOZ HUMANA GRAVADA (COM CORTE DE SILÊNCIOS/RETAKES)
def cmd_preparar_voz(a):
    """Recebe áudio gravado pelo criador (.wav/.mp3/.m4a/.ogg), limpa ruído/EQ/compressor,
    corta silêncios longos (> max_pausa), alinha frase a frase com o roteiro (descartando takes repetidos!)
    e devolve voz_studio.wav + narr_meta.json pronto para sincronizar o vídeo!"""
    import difflib
    import unicodedata
    import numpy as np
    from audio_synth import SR, write_wav
    from faster_whisper import WhisperModel

    arq_in = Path(a.audio).resolve()
    out_dir = Path(a.output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    perfil = carregar_perfil(a.perfil)
    ncfg = perfil["narracao"]

    clean_full = out_dir / "voz_limpa_bruta.wav"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(arq_in),
        "-af", "highpass=f=85,afftdn=nf=-25,equalizer=f=140:width_type=o:width=1.2:g=2.0,equalizer=f=3600:width_type=o:width=1.4:g=2.2,acompressor=threshold=-20dB:ratio=3.2:attack=6:release=130:makeup=3dB",
        "-ar", str(SR), "-ac", "2", str(clean_full),
    ], check=True)

    r16 = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clean_full), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True)
    a16 = np.frombuffer(r16.stdout, dtype=np.int16).copy().astype(np.float32) / 32768.0
    wm = WhisperModel(a.modelo_whisper, device="cpu", compute_type="int8")
    segs_raw, _ = wm.transcribe(a16, language="pt", word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    segs = [s for s in segs_raw if s.text.strip()]

    r_st = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clean_full), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    pcm_all = np.frombuffer(r_st.stdout, dtype=np.float32).copy()
    if len(pcm_all) % 2:
        pcm_all = pcm_all[:-1]
    pcm_all = pcm_all.reshape(-1, 2)

    def norm(s: str) -> str:
        t = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z0-9 ]", "", t)

    # Remove takes repetidos consecutivos (regra fluxo-de-edicao: último take completo vence!)
    segs_filtrados = []
    for s in segs:
        if segs_filtrados:
            sim = difflib.SequenceMatcher(None, norm(segs_filtrados[-1].text), norm(s.text)).ratio()
            if sim >= 0.68:
                print(f"  [Retake descartado] '{segs_filtrados[-1].text.strip()}' -> mantendo take novo '{s.text.strip()}'")
                segs_filtrados[-1] = s
                continue
        segs_filtrados.append(s)

    partes_pcm, meta_frases, palavras_out = [], [], []
    cur_t = 0.0
    pad_s = 0.07
    fade_n = int(0.02 * SR)
    ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    for idx, s in enumerate(segs_filtrados):
        t0 = max(0.0, float(s.start) - pad_s)
        t1 = min(len(pcm_all) / SR, float(s.end) + pad_s)
        i0, i1 = int(round(t0 * SR)), int(round(t1 * SR))
        trecho = pcm_all[i0:i1].copy()
        if len(trecho) > 2 * fade_n:
            trecho[:fade_n] *= ramp
            trecho[-fade_n:] *= ramp[::-1]
        eh_ult = (idx == len(segs_filtrados) - 1)
        pausa = ncfg["cauda_loop_s"] if (eh_ult and a.loop) else float(a.pausa)
        sil = np.zeros((int(round(pausa * SR)), 2), dtype=np.float32)
        bloco = np.vstack([trecho, sil]) if len(sil) else trecho
        dur_fala, dur_bloco = len(trecho) / SR, len(bloco) / SR

        offset = cur_t - t0
        for w in (s.words or []):
            if w.word.strip():
                palavras_out.append({
                    "inicio": round(max(cur_t, w.start + offset), 3),
                    "fim": round(min(cur_t + dur_fala, w.end + offset), 3),
                    "palavra": w.word.strip(),
                })
        meta_frases.append({
            "id": f"f{idx+1:02d}",
            "texto": s.text.strip(),
            "inicio": round(cur_t, 3),
            "fim_fala": round(cur_t + dur_fala, 3),
            "fim_bloco": round(cur_t + dur_bloco, 3),
        })
        cur_t += dur_bloco
        partes_pcm.append(bloco)

    # Se roteiro foi passado, corrige grafia de nomes próprios usando o texto inteiro do roteiro
    if a.roteiro and Path(a.roteiro).exists():
        rot = ler_json(Path(a.roteiro).resolve(), {})
        if rot and "frases" in rot and len(rot["frases"]) == len(meta_frases):
            for mf, rf in zip(meta_frases, rot["frases"]):
                mf["texto"] = rf["texto"]
            palavras_out = _alinhar_ortografia_roteiro(meta_frases, palavras_out)

    voz_final = out_dir / "voz_studio.wav"
    write_wav(voz_final, np.concatenate(partes_pcm, axis=0))
    gravar_json(out_dir / "narr_meta.json", {
        "duracao_total": round(cur_t, 3),
        "loop": a.loop,
        "arquivo_audio": str(voz_final),
        "frases": meta_frases,
        "palavras": palavras_out,
    })
    print(f"Voz humana pronta e sincronizada: {voz_final} ({cur_t:.3f}s, {len(meta_frases)} frases, {len(palavras_out)} palavras)")


# ================================================================ 7. POLAROIDS & MOTIONS PROCEDURAIS
def cmd_polaroid(a):
    import cv2
    import numpy as np
    cfg = ler_json(Path(a.config).resolve())
    out_dir = Path(a.output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    L, A = int(cfg.get("largura", 1080)), int(cfg.get("altura", 1920))
    fotos = cfg["fotos"]
    base_im = cv2.imread(str(Path(fotos[0]["arquivo"]).resolve()))
    bg = cv2.GaussianBlur(cv2.resize(base_im, (L, A), interpolation=cv2.INTER_CUBIC), (61, 61), 24)
    canvas = np.clip(bg.astype(np.float32) * 0.32, 0, 255).astype(np.uint8)
    rng = np.random.default_rng(2004)
    geradas = []

    for idx, f in enumerate(fotos):
        im = cv2.imread(str(Path(f["arquivo"]).resolve()))
        small = cv2.resize(im, (340, 255), interpolation=cv2.INTER_AREA)
        soft = cv2.resize(small, (840, 630), interpolation=cv2.INTER_LINEAR)
        noise = rng.normal(0, float(f.get("ruido", 7.0)), soft.shape).astype(np.float32)
        soft = np.clip(soft.astype(np.float32) + noise, 0, 255).astype(np.uint8)

        pw, ph = 900, 736
        card = np.full((ph, pw, 3), (226, 230, 234), dtype=np.uint8)
        card[28:28 + 630, 30:30 + 840] = soft
        cv2.rectangle(card, (29, 27), (30 + 840, 28 + 630), (60, 60, 60), 2)
        cv2.putText(card, f.get("legenda", ""), (48, 704), cv2.FONT_HERSHEY_DUPLEX, 0.86, (35, 35, 40), 2, cv2.LINE_AA)

        pad = 120
        rgba = np.zeros((ph + 2 * pad, pw + 2 * pad, 4), dtype=np.uint8)
        rgba[pad:pad + ph, pad:pad + pw, :3] = card
        rgba[pad:pad + ph, pad:pad + pw, 3] = 255
        M = cv2.getRotationMatrix2D(((pw + 2 * pad) / 2, (ph + 2 * pad) / 2), float(f.get("angulo", -2.5)), 1.0)
        rot = cv2.warpAffine(rgba, M, (pw + 2 * pad, ph + 2 * pad), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        sh = cv2.GaussianBlur(rot[:, :, 3], (35, 35), 14).astype(np.float32) / 255.0 * 0.78
        rh, rw = rot.shape[:2]
        cx, cy = f.get("centro", [L // 2, int(A * 0.62)])
        x0, y0 = int(cx - rw // 2), int(cy - rh // 2)
        if idx > 0:
            canvas = (canvas.astype(np.float32) * 0.72).astype(np.uint8)
        for sy_off, sx_off, is_sh in [(14, 10, True), (0, 0, False)]:
            yy0, xx0 = max(0, y0 + sy_off), max(0, x0 + sx_off)
            yy1, xx1 = min(A, y0 + sy_off + rh), min(L, x0 + sx_off + rw)
            ry0, rx0 = yy0 - (y0 + sy_off), xx0 - (x0 + sx_off)
            ry1, rx1 = ry0 + (yy1 - yy0), rx0 + (xx1 - xx0)
            roi = canvas[yy0:yy1, xx0:xx1].astype(np.float32)
            if is_sh:
                a_s = sh[ry0:ry1, rx0:rx1, None]
                canvas[yy0:yy1, xx0:xx1] = np.clip(roi * (1.0 - a_s), 0, 255).astype(np.uint8)
            else:
                a_c = rot[ry0:ry1, rx0:rx1, 3:4].astype(np.float32) / 255.0
                fg = rot[ry0:ry1, rx0:rx1, :3].astype(np.float32)
                canvas[yy0:yy1, xx0:xx1] = np.clip(roi * (1.0 - a_c) + fg * a_c, 0, 255).astype(np.uint8)
        out_p = out_dir / f"polaroid_stack_{idx}.png"
        cv2.imwrite(str(out_p), canvas)
        geradas.append(str(out_p))
    print("Polaroids geradas:\n  " + "\n  ".join(geradas))


def cmd_gerar_motion(a):
    from motion_fx import gerar_motion_clip
    spec = ler_json(Path(a.spec).resolve())
    out_p = gerar_motion_clip(spec, Path(a.output).resolve())
    print(f"Motion HTML5/SVG gerado: {out_p} ({out_p.stat().st_size // 1024} KB)")


def cmd_ganchos(a):
    arq = SKILL_DIR / "referencias" / "hooks.json"
    dados = ler_json(arq, {})
    modelos = dados.get("modelos", [])
    if a.listar_familias:
        for fam, qtd in dados.get("familias", {}).items():
            print(f"  - {fam} ({qtd} matrizes)")
        return
    res = modelos
    if a.familia:
        q = a.familia.lower()
        res = [m for m in res if q in m["familia"].lower() or q in m["categoria"].lower()]
    if a.busca:
        q = a.busca.lower()
        res = [m for m in res if q in m["modelo"].lower() or q in m["gancho_textual"].lower() or q in m["familia"].lower()]
    for m in res[: a.top]:
        print(f"[#{m['numero']:03d} · {m['familia']}] ({m['categoria']})")
        print(f"  Fórmula : {m['modelo']}")
        print(f"  Textual : {m['gancho_textual']}")
        print(f"  Visual  : {m['gancho_visual']}\n")


# ================================================================ 8. ANALISADOR DE REFERÊNCIAS
def cmd_analisar_ref(a):
    import cv2
    import numpy as np
    vid = Path(a.video).resolve()
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(vid)],
        capture_output=True, text=True, check=True,
    )
    meta = json.loads(pr.stdout)
    vs = next(s for s in meta["streams"] if s["codec_type"] == "video")
    W, H = int(vs["width"]), int(vs["height"])
    dur = float(meta["format"]["duration"])
    num, den = [int(x) for x in vs["r_frame_rate"].split("/")]
    fps = round(num / max(1, den), 3)

    cap = cv2.VideoCapture(str(vid))
    cortes, zooms = [], []
    grad_y_acc = np.zeros(H, dtype=np.float64)
    prev_gray = None
    idx = 0
    step = max(1, int(dur // 60) + 1)
    while True:
        ok = cap.grab()
        if not ok:
            break
        if idx % step == 0:
            ok2, frame = cap.retrieve()
            if not ok2:
                break
            small = cv2.resize(frame, (480, int(480 * H / W)), interpolation=cv2.INTER_AREA)
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            if idx % (step * 4) == 0:
                full_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                grad_y_acc[:-1] += np.abs(np.diff(full_gray.astype(np.float32), axis=0)).mean(axis=1)
            if prev_gray is not None:
                diff = float(np.mean(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32))))
                if diff > 26.0 and (not cortes or (idx / fps - cortes[-1]) > 0.35):
                    cortes.append(round(idx / fps, 2))
                else:
                    pts = cv2.goodFeaturesToTrack(prev_gray, maxCorners=90, qualityLevel=0.03, minDistance=10)
                    if pts is not None and len(pts) >= 10:
                        nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, pts, None)
                        p0, p1 = pts[st.flatten() == 1], nxt[st.flatten() == 1]
                        if len(p0) >= 8:
                            M, _ = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC)
                            if M is not None:
                                sc = math.hypot(float(M[0, 0]), float(M[1, 0]))
                                if 0.90 <= sc <= 1.12:
                                    zooms.append(sc)
            prev_gray = gray
        idx += 1
    cap.release()

    y_lo, y_hi = int(H * 0.25), int(H * 0.55)
    split_y = int(y_lo + np.argmax(grad_y_acc[y_lo:y_hi]))
    r_ln = subprocess.run(
        ["ffmpeg", "-i", str(vid), "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json", "-vn", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    j0, j1 = r_ln.stderr.rfind("{"), r_ln.stderr.rfind("}") + 1
    loud = json.loads(r_ln.stderr[j0:j1]) if j0 >= 0 and j1 > j0 else {}

    print(json.dumps({
        "arquivo": str(vid),
        "resolucao": f"{W}x{H}",
        "formato": "9:16" if H > W else "16:9",
        "fps": fps,
        "pix_fmt": vs.get("pix_fmt"),
        "profile": vs.get("profile"),
        "duracao_s": round(dur, 2),
        "tamanho_mb": round(vid.stat().st_size / (1024 * 1024), 2),
        "cortes_detectados": len(cortes),
        "cadencia_media_s": round(dur / max(1, len(cortes) + 1), 2),
        "tempos_cortes_s": cortes[:30],
        "split_y_provavel_px": split_y,
        "split_topo_pct": round(100.0 * split_y / H, 1),
        "zoom_medio_por_amostra": round(float(np.mean(zooms)), 5) if zooms else 1.0,
        "camera_em_movimento_pct": round(100.0 * sum(abs(z - 1.0) > 0.0008 for z in zooms) / max(1, len(zooms)), 1),
        "loudness": {
            "integrado_lufs": loud.get("input_i"),
            "true_peak_dbtp": loud.get("input_tp"),
            "lra_lu": loud.get("input_lra"),
        },
    }, ensure_ascii=False, indent=2))


# ================================================================ 9. MOTOR DE LEGENDAS INTERATIVAS (4 ESTILOS)
def _limpar_ass(txt: str) -> str:
    return txt.replace("{", "(").replace("}", ")").replace("\\", "/")


def _formatar_marcadores_cor(txt: str, tip: dict, caixa_alta: bool = True) -> tuple[str, str]:
    """Converte *OURO*, +VERDE+ e !VERMELHO! em tags ASS e devolve (texto_formatado, cor_dominante_ass)."""
    ouro = tip["cor_ouro_ass"]
    verde = tip.get("cor_verde_ass", "&H0081B910&")
    verm = tip["cor_alerta_ass"]
    branco = tip["cor_texto_ass"]
    base = _limpar_ass(txt).upper() if caixa_alta else _limpar_ass(txt)
    dom = ouro
    if "!" in base:
        dom = verm
    elif "+" in base:
        dom = verde
    base = re.sub(r"\*([^*]+)\*", lambda m: f"{{\\c{ouro}}}{m.group(1)}{{\\c{branco}}}", base)
    base = re.sub(r"\+([^+]+)\+", lambda m: f"{{\\c{verde}}}{m.group(1)}{{\\c{branco}}}", base)
    base = re.sub(r"!([^!]+)!", lambda m: f"{{\\c{verm}}}{m.group(1)}{{\\c{branco}}}", base)
    return f"{{\\c{branco}}}{base}", dom


def _escrever_ass_plano(ass_path: Path, plano: dict, perfil: dict) -> None:
    L, A = perfil["video"]["largura"], perfil["video"]["altura"]
    tip = perfil["tipografia"]
    estilo_leg = plano.get("estilo_legenda", tip.get("estilo_legenda_padrao", "seletiva"))
    y_leg = int(plano.get("y_legenda", tip["y_legenda"]))
    dy = tip["slide_entrada_px"]
    ms_in = tip["slide_entrada_ms"]
    fad = tip["fade_ms"]
    cx = L // 2

    def fmt_t(t):
        t = max(0.0, float(t))
        return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"

    linhas = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {L}", f"PlayResY: {A}", "WrapStyle: 0", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        f"Style: RefLeg,{tip['fonte_principal']},{tip['tamanho_legenda']},{tip['cor_texto_ass']},{tip['cor_texto_ass']},"
        f"&H45000000,&HA5000000,0,0,0,0,100,100,0.5,0,1,{tip['outline']},{tip['shadow']},5,50,50,0,1",
        f"Style: GlowBg,{tip['fonte_principal']},{tip['tamanho_legenda']},{tip['cor_ouro_ass']},{tip['cor_ouro_ass']},"
        f"{tip['cor_ouro_ass']},&H00000000,0,0,0,0,100,100,0.5,0,1,6.0,0,5,50,50,0,1",
        f"Style: PillLeg,{tip['fonte_principal']},{tip['tamanho_legenda']},{tip['cor_texto_ass']},{tip['cor_texto_ass']},"
        f"&H20141414,&HC8141414,0,0,0,0,100,100,0.8,0,3,12,0,5,50,50,0,1",
        f"Style: EraTag,{tip['fonte_principal']},{tip['tamanho_badge_era']},{tip['cor_ouro_ass']},{tip['cor_ouro_ass']},"
        f"&H50000000,&H95000000,0,0,0,0,100,100,2.2,0,3,12,0,8,40,40,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    palavras = plano.get("palavras", [])
    legendas = plano.get("legendas", [])

    if estilo_leg in ("interativa_pop", "pilula_ativa") and palavras:
        # Agrupa palavras em linhas curtas SEMPRE 100% centralizadas (regra oficio-motion §5!)
        max_w = int(tip.get("max_palavras_por_linha", 4))
        grupos = [palavras[i:i + max_w] for i in range(0, len(palavras), max_w)]
        ouro = tip["cor_ouro_ass"]
        branco = tip["cor_texto_ass"]
        for g_idx, grp in enumerate(grupos):
            prox_s = float(grupos[g_idx + 1][0]["inicio"]) if g_idx + 1 < len(grupos) else float(grp[-1]["fim"]) + 0.30
            for k, w_cur in enumerate(grp):
                ws = float(w_cur["inicio"])
                we = float(grp[k + 1]["inicio"]) if k + 1 < len(grp) else min(prox_s, float(w_cur["fim"]) + 0.35)
                if we <= ws + 0.01:
                    continue
                partes_txt = []
                partes_glow = []
                for j, w_it in enumerate(grp):
                    wp = _limpar_ass(w_it["palavra"]).upper()
                    if j < k:
                        partes_txt.append(f"{{\\alpha&H00&\\c{branco}}}{wp}")
                        partes_glow.append(f"{{\\alpha&HFF&}}{wp}")
                    elif j == k:
                        cor_w = tip["cor_alerta_ass"] if w_it.get("alerta") else ouro
                        partes_txt.append(f"{{\\alpha&H00&\\c{cor_w}}}{wp}")
                        partes_glow.append(f"{{\\alpha&H55&\\c{cor_w}\\3c{cor_w}}}{wp}")
                    else:
                        partes_txt.append(f"{{\\alpha&H88&\\c{branco}}}{wp}")
                        partes_glow.append(f"{{\\alpha&HFF&}}{wp}")
                st_name = "PillLeg" if estilo_leg == "pilula_ativa" else "RefLeg"
                if estilo_leg == "interativa_pop":
                    linhas.append(
                        f"Dialogue: 1,{fmt_t(ws)},{fmt_t(we)},GlowBg,,0,0,0,,"
                        f"{{\\pos({cx},{y_leg})\\blur12}}" + " ".join(partes_glow)
                    )
                linhas.append(
                    f"Dialogue: 2,{fmt_t(ws)},{fmt_t(we)},{st_name},,0,0,0,,"
                    f"{{\\pos({cx},{y_leg})}}" + " ".join(partes_txt)
                )
    elif estilo_leg == "enfase_youtube":
        # Estilo Lucas Leite 16:9: sem legenda contínua; só frases/palavras de ênfase com brilho difuso + pop!
        for c in legendas:
            if "enfase" in c and not c["enfase"]:
                continue
            s, e = float(c["inicio"]), float(c["fim"])
            txt_fmt, cor_dom = _formatar_marcadores_cor(c["texto"], tip, caixa_alta=False)
            txt_puro = re.sub(r"[*+!]", "", _limpar_ass(c["texto"]))
            yc = int(c.get("y", y_leg))
            # Camada 1: Aura neon difusa atrás (\blur14)
            linhas.append(
                f"Dialogue: 1,{fmt_t(s)},{fmt_t(e)},GlowBg,,0,0,0,,"
                f"{{\\fad(80,120)\\pos({cx},{yc})\\c{cor_dom}\\3c{cor_dom}\\alpha&H68&\\blur14"
                f"\\t(0,110,\\fscx108\\fscy108)\\t(110,240,\\fscx100\\fscy100)}}{txt_puro}"
            )
            # Camada 2: Texto nítido na frente com pop suave
            linhas.append(
                f"Dialogue: 2,{fmt_t(s)},{fmt_t(e)},RefLeg,,0,0,0,,"
                f"{{\\fad(65,110)\\move({cx},{yc + dy},{cx},{yc},0,{ms_in})"
                f"\\t(0,110,\\fscx108\\fscy108)\\t(110,240,\\fscx100\\fscy100)}}{txt_fmt}"
            )
    else:
        # "seletiva" padrão
        for c in legendas:
            s, e = float(c["inicio"]), float(c["fim"])
            txt = c["texto"] if "\\c&H" in c["texto"] else _formatar_marcadores_cor(c["texto"], tip, caixa_alta=True)[0]
            yc = int(c.get("y", y_leg))
            linhas.append(
                f"Dialogue: 2,{fmt_t(s)},{fmt_t(e)},RefLeg,,0,0,0,,"
                f"{{\\fad({fad},{fad})\\move({cx},{yc + dy},{cx},{yc},0,{ms_in})}}{txt}"
            )

    for b in plano.get("badges", []):
        yb = int(b.get("y", tip["y_badge_era"]))
        linhas.append(
            f"Dialogue: 3,{fmt_t(b['inicio'])},{fmt_t(b['fim'])},EraTag,,0,0,0,,"
            f"{{\\fad(200,200)\\move({cx},{yb - 28},{cx},{yb},0,240)}}{_limpar_ass(b['texto']).upper()}"
        )
    ass_path.write_text("\n".join(linhas) + "\n", encoding="utf-8")


# ================================================================ 10. RENDERIZADOR MULTI-FORMATO & CÂMERAS DIVIDIDAS
def _gerar_overlays(pasta_build: Path, perfil: dict, split_y_override: int | None = None) -> tuple[Path, Path]:
    import cv2
    import numpy as np
    L, A = perfil["video"]["largura"], perfil["video"]["altura"]
    cam_h = split_y_override or perfil["layout"]["cam_h"]
    hb = perfil["layout"]["split_grad_meia_banda_px"]
    amax = perfil["layout"]["split_grad_alpha_max"]

    yy, xx = np.mgrid[0:A, 0:L].astype(np.float32)
    nx, ny = (xx - L / 2.0) / (L / 2.0), (yy - A / 2.0) / (A / 2.0)
    rad = np.sqrt(nx ** 2 + (ny * 0.85) ** 2)
    vig = np.clip((rad - 0.58) / 0.62, 0.0, 1.0) ** 1.6 * 140.0

    sp = np.zeros((A, L, 4), dtype=np.uint8)
    band = np.zeros((A, L), dtype=np.float32)
    mb = np.abs(yy - cam_h) <= hb
    band[mb] = amax * (0.5 * (1.0 + np.cos(math.pi * (yy[mb] - cam_h) / hb))) ** 1.3
    top_s = np.clip((180.0 - yy) / 180.0, 0.0, 1.0) ** 1.5 * 80.0
    sp[:, :, 3] = np.clip(np.maximum(np.maximum(band, vig * 0.6), top_s), 0, 240).astype(np.uint8)
    sp_p = pasta_build / f"split_grad_{L}x{A}_{cam_h}.png"
    cv2.imwrite(str(sp_p), sp)

    fl = np.zeros((A, L, 4), dtype=np.uint8)
    sb = np.zeros((A, L), dtype=np.float32)
    y_leg = perfil["tipografia"]["y_legenda"]
    ms = np.abs(yy - y_leg) <= 84
    sb[ms] = 135.0 * (0.5 * (1.0 + np.cos(math.pi * (yy[ms] - y_leg) / 84.0))) ** 1.5
    top_f = np.clip((200.0 - yy) / 200.0, 0.0, 1.0) ** 1.4 * 115.0
    bot_f = np.clip((yy - (A - 200.0)) / 200.0, 0.0, 1.0) ** 1.4 * 120.0
    fl[:, :, 3] = np.clip(np.maximum.reduce([vig, sb, top_f, bot_f]), 0, 228).astype(np.uint8)
    fl_p = pasta_build / f"full_vig_{L}x{A}.png"
    cv2.imwrite(str(fl_p), fl)
    return sp_p, fl_p


def _curva_ffmpeg(curva: str, dur: float) -> str:
    u = f"min(1\\,t/{max(0.05, dur):.3f})"
    if curva == "linear":
        return u
    if curva == "speed_ramp_in":
        return f"pow({u}\\,4)"
    if curva == "speed_ramp_out":
        return f"(1-pow(2\\,-10*{u}))"
    if curva == "punch":
        return f"(1-pow(1-{u}\\,2.5))"
    return f"(1-pow(1-{u}\\,3))"


def _extrair_stereo(arq: Path, ss: float, dur: float, sr: int, speed: float = 1.0):
    import numpy as np
    af = f"atempo={min(2.0, max(0.5, speed)):.4f}" if abs(speed - 1.0) > 0.02 else "anull"
    r = subprocess.run([
        "ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-t", f"{dur * speed:.3f}",
        "-i", str(arq), "-af", af, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-",
    ], capture_output=True, check=True)
    arr = np.frombuffer(r.stdout, dtype=np.float32).copy()
    if len(arr) % 2:
        arr = arr[:-1]
    pcm = arr.reshape(-1, 2) if len(arr) else np.zeros((1, 2), dtype=np.float32)
    alvo = int(round(dur * sr))
    return np.pad(pcm, ((0, alvo - len(pcm)), (0, 0))) if len(pcm) < alvo else pcm[:alvo]


def _obter_cam_crop(sc: dict, src_p: Path, cam_h: int, larg_out: int, perfil: dict, cache: dict) -> list[int]:
    if "cam_crop" in sc:
        return [par(v) for v in sc["cam_crop"]]
    key = f"{src_p}:{cam_h}:{larg_out}"
    if key not in cache:
        cache[key] = detectar_webcam(src_p, cam_h, larg_out, perfil["layout"].get("olhos_altura_pct", 0.35))
    det = cache[key]
    if not det or not det.get("cam_crop"):
        sys.exit(f"Não consegui detectar rosto/webcam em {src_p.name}. Informe 'cam_crop' ou troque o modo.")
    return det["cam_crop"]


def cmd_renderizar(a):
    import cv2
    import numpy as np
    from audio_synth import build_sfx_item, synth_action_music, synth_horror_score, write_wav
    from motion_fx import apply_entry_transition, gerar_motion_clip, render_face_locked_clip, render_react_pip_clip

    plano_p = Path(a.plano).resolve()
    plano = ler_json(plano_p)
    if not plano or "cenas" not in plano:
        sys.exit("plano.json inválido: campo 'cenas' obrigatório.")

    base_dir = plano_p.parent
    perfil = carregar_perfil(plano.get("perfil", "padrao_vertical"), formato_override=plano.get("formato"))
    L, A = perfil["video"]["largura"], perfil["video"]["altura"]
    is_vert = A > L
    FPS = perfil["video"]["fps"]
    CAM_H = perfil["layout"]["cam_h"]
    JOGO_H = A - CAM_H
    SR = perfil["audio"]["sample_rate"]

    tk_dir = base_dir / "_TARKOV"
    build_dir = tk_dir / "build"
    renders_dir = tk_dir / "renders"
    build_dir.mkdir(parents=True, exist_ok=True)
    renders_dir.mkdir(parents=True, exist_ok=True)

    est = ler_json(tk_dir / "projeto.json", {"projeto": plano.get("nome", base_dir.name), "perfil": perfil["nome"], "versao_render": 0})
    nova_v = int(est.get("versao_render", 0)) + 1

    sp_png, fl_png = _gerar_overlays(build_dir, perfil)
    font_dir = build_dir / "fontes"
    font_dir.mkdir(exist_ok=True)
    for f in FONTES_LOCAIS.glob("*.ttf"):
        shutil.copy(f, font_dir / f.name)

    ass_p = build_dir / "legenda.ass"
    _escrever_ass_plano(ass_p, plano, perfil)

    cam_cache = {}
    seg_files = []
    cenas = plano["cenas"]
    total_dur = float(cenas[-1]["fim"])
    print(f"[1/4] Renderizando {len(cenas)} cenas ({total_dur:.2f}s, {L}x{A}) -> v{nova_v:02d}...")

    for idx, sc in enumerate(cenas):
        cid = sc.get("id", f"s{idx+1:02d}")
        out_s, out_e = float(sc["inicio"]), float(sc["fim"])
        dur = out_e - out_s
        mode = sc.get("mode", "full_aim")
        spd = float(sc.get("speed", 1.0))
        src_ss = float(sc.get("src_inicio", 0.0))
        z0, z1 = float(sc.get("z0", 1.0)), float(sc.get("z1", 1.06))
        x0_p, x1_p = float(sc.get("x0_p", 0.5)), float(sc.get("x1_p", 0.5))
        curva = sc.get("curva", "ease_out")
        flash = bool(sc.get("flash", False))
        dark = bool(sc.get("dark", False))
        fade_black = float(sc.get("fade_out_black", 0.0))

        out_mp4 = build_dir / f"sc_{idx:02d}.mp4"
        assinatura = json.dumps({"sc": sc, "L": L, "A": A}, sort_keys=True)
        sig_p = build_dir / f"sc_{idx:02d}.sig"
        if out_mp4.exists() and sig_p.exists() and sig_p.read_text(encoding="utf-8") == assinatura:
            print(f"      [{cid}] {out_s:5.2f}-{out_e:5.2f}s ({mode}) -> em cache")
            seg_files.append(out_mp4)
            continue

        prog = _curva_ffmpeg(curva, dur)
        z_expr = f"({z0:.4f}+({z1 - z0:.4f})*{prog})"
        xp_expr = f"({x0_p:.4f}+({x1_p - x0_p:.4f})*min(1\\,t/{max(0.05, dur):.3f}))"
        grade = ",eq=contrast=1.12:brightness=-0.03:saturation=0.86" if dark else ",eq=contrast=1.05:saturation=0.98"
        flash_f = ",fade=t=in:st=0:d=0.13:color=white" if flash else ""
        black_f = f",fade=t=out:st={max(0.0, dur - fade_black):.3f}:d={fade_black:.3f}:color=black" if fade_black > 0 else ""

        # Se a cena define um motion_spec inline, gera o arquivo de motion na hora!
        if sc.get("motion_spec"):
            mspec = dict(sc["motion_spec"], largura=L, altura=A, fps=FPS, duracao=dur)
            src_p = gerar_motion_clip(mspec, build_dir / f"gen_mo_{idx:02d}.mp4")
            src_ss, spd = 0.0, 1.0
        else:
            src_p = _resolver_caminho(base_dir, sc["arquivo"])

        print(f"      [{cid}] {out_s:5.2f}-{out_e:5.2f}s ({mode}, curva={curva}) <- {src_p.name}")

        # --- MODO A: IMAGEM / POLAROID ---
        if mode == "polaroid" or src_p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            fc = (
                f"[0:v]scale={L}:{A}:force_original_aspect_ratio=increase,crop={L}:{A},"
                f"scale=w='trunc({L}*{z_expr}/2)*2':h='trunc({A}*{z_expr}/2)*2':eval=frame:flags=bicubic,"
                f"crop={L}:{A}:(iw-{L})/2:(ih-{A})/2[bg];"
                f"[bg][1:v]overlay=0:0,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
            )
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", f"{dur:.3f}", "-i", str(src_p),
                "-i", str(fl_png), "-filter_complex", fc, "-map", "[v]", "-an",
                "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-r", str(FPS), "-t", f"{dur:.3f}", str(out_mp4),
            ], check=True)

        # --- MODO B: TRAVA NO ROSTO YUNET ---
        elif mode == "full_aim" and sc.get("trava_rosto", False):
            raw_fl = build_dir / f"fl_raw_{idx:02d}.mp4"
            render_face_locked_clip(src_p, raw_fl, YUNET, src_ss, dur, spd, L, A, FPS, zoom=max(z0, z1, 1.22))
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_fl), "-i", str(fl_png),
                "-filter_complex", f"[0:v]unsharp=3:3:0.35:3:3:0.0{grade}[bg];[bg][1:v]overlay=0:0,format=yuv420p{flash_f}{black_f}[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", str(out_mp4)
            ], check=True)
            raw_fl.unlink(missing_ok=True)

        # --- MODO C: REACT PICTURE-IN-PICTURE (9:16 e 16:9) ---
        elif mode == "react_pip":
            cam_src = _resolver_caminho(base_dir, sc.get("arquivo_cam", sc["arquivo"]))
            cam_ss = float(sc.get("cam_inicio", src_ss))
            bg_tmp = build_dir / f"pip_bg_{idx:02d}.mp4"
            cap = cv2.VideoCapture(str(src_p))
            W, H = int(cap.get(3)), int(cap.get(4))
            cap.release()
            pts_m = 1.0 / spd
            if is_vert and sc.get("fundo_wide", True) and W > H:
                fw = perfil["layout"]["wide_frame_largura"]
                fh = par(fw * H / W)
                wy = int(sc.get("wide_y", 760))
                bhex = perfil["layout"]["wide_frame_borda_hex"]
                fc_bg = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),split=2[vbg][vfg];"
                    f"[vbg]scale={L}:{A}:force_original_aspect_ratio=increase,crop={L}:{A},boxblur=32:3,eq=brightness=-0.26:saturation=0.55[bg];"
                    f"[vfg]scale={fw}:{fh}:flags=lanczos{grade},pad={fw+8}:{fh+8}:4:4:color={bhex}[fg];"
                    f"[bg][fg]overlay=(W-w)/2:{wy},fps={FPS},format=yuv420p[v]"
                )
            else:
                base_w = par(max(L, W * A / H))
                base_h = par(max(A, H * L / W))
                fc_bg = f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),scale={base_w}:{base_h}:flags=lanczos{grade},crop={L}:{A}:(iw-{L})/2:(ih-{A})/2,fps={FPS},format=yuv420p[v]"
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error", "-ss", f"{src_ss:.3f}", "-t", f"{dur * spd + 0.15:.3f}",
                "-i", str(src_p), "-filter_complex", fc_bg, "-map", "[v]", "-an",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "15", "-t", f"{dur:.3f}", str(bg_tmp)
            ], check=True)
            ccrop = _obter_cam_crop(sc, cam_src, 500, 600, perfil, cam_cache)
            render_react_pip_clip(
                bg_tmp, cam_src, ccrop, out_mp4, cam_ss, dur, spd, L, A, FPS,
                pip_pos=sc.get("pip_pos", perfil["layout"].get("pip_pos_padrao", "topo_esq")),
                pip_escala=float(sc.get("pip_escala", perfil["layout"].get("pip_escala_padrao", 0.28))),
                cor_borda_hex=perfil["tipografia"]["cor_ouro_hex"],
            )
            bg_tmp.unlink(missing_ok=True)

        # --- MODO D: EXPLICATIVO CÂMERA + CARD LATERAL/SUPERIOR (Ref 05 Lucas Leite!) ---
        elif mode == "explicativo_cam_card":
            if sc.get("card_motion_spec"):
                cw_card = 940 if is_vert else 920
                ch_card = 720 if is_vert else 660
                cspec = dict(sc["card_motion_spec"], largura=cw_card, altura=ch_card, fps=FPS, duracao=dur)
                card_p = gerar_motion_clip(cspec, build_dir / f"card_mo_{idx:02d}.mp4")
                card_ss = 0.0
                card_is_img = False
            else:
                card_p = _resolver_caminho(base_dir, sc["arquivo_secundario"])
                card_ss = float(sc.get("sec_inicio", 0.0))
                card_is_img = card_p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")

            pts_m = 1.0 / spd
            in_card = ["-loop", "1", "-t", f"{dur:.3f}", "-i", str(card_p)] if card_is_img else ["-ss", f"{card_ss:.3f}", "-t", f"{dur + 0.15:.3f}", "-i", str(card_p)]
            bhex = perfil["layout"]["wide_frame_borda_hex"]

            if is_vert:
                # 9:16: Card explicativo íntegro no topo (y=82..645) + legenda livre em y=700 + apresentador na base (1160px)!
                cam_hb = int(perfil["layout"].get("explicativo_cam_base_h", 1160))
                top_hb = A - cam_hb
                card_y = int(perfil["layout"].get("explicativo_card_y", 82))
                ccrop = _obter_cam_crop(sc, src_p, cam_hb, L, perfil, cam_cache)
                cw, ch, cx_c, cy_c = ccrop
                sp_exp, _ = _gerar_overlays(build_dir, perfil, split_y_override=top_hb)
                fc = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),split=2[c1][c2];"
                    f"[c1]scale={L}:{top_hb}:force_original_aspect_ratio=increase,crop={L}:{top_hb},boxblur=34:3,eq=brightness=-0.28:saturation=0.50[topbg];"
                    f"[c2]crop={cw}:{ch}:{cx_c}:{cy_c},scale={L}:{cam_hb}:flags=lanczos,unsharp=3:3:0.4:3:3:0.0[botcam];"
                    f"[1:v]scale=760:-2:flags=lanczos,pad=iw+8:ih+8:4:4:color={bhex}[crd];"
                    f"[topbg][crd]overlay=(W-w)/2:{card_y}[topcomp];"
                    f"[topcomp][botcam]vstack=inputs=2[stk];"
                    f"[stk][2:v]overlay=0:0,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
                )
                subprocess.run([
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-ss", f"{src_ss:.3f}", "-t", f"{dur * spd + 0.15:.3f}", "-i", str(src_p),
                    *in_card, "-i", str(sp_exp),
                    "-filter_complex", fc, "-map", "[v]", "-an",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-r", str(FPS), "-t", f"{dur:.3f}", str(out_mp4)
                ], check=True)
            else:
                # 16:9 YouTube (Ref 05!): Apresentador deslocado pro terço oposto (~135% zoom) + Card flutuando na direita!
                lado_cam = sc.get("lado_cam", "esq")
                ccrop = _obter_cam_crop(sc, src_p, A, L, perfil, cam_cache)
                # Usa rosto detectado para centralizar o apresentador no terço desejado
                det = cam_cache.get(f"{src_p}:{A}:{L}") or detectar_webcam(src_p, A, L, 0.35)
                fx, fy, fw, fh = det["rosto"] if det and det.get("rosto") else [L * 0.45, A * 0.3, 200, 260]
                W_src, H_src = det["video_w"], det["video_h"]
                sc_z = 1.32
                sw, sh = par(W_src * (L / W_src) * sc_z), par(H_src * (A / H_src) * sc_z)
                fx_s = (fx + fw * 0.5) * (sw / W_src)
                fy_s = (fy + fh * 0.38) * (sh / H_src)
                target_screen_x = L * (0.28 if lado_cam == "esq" else 0.72)
                crop_x = int(max(0, min(sw - L, fx_s - target_screen_x)))
                crop_y = int(max(0, min(sh - A, fy_s - A * 0.35)))
                card_x = int(L * 0.52) if lado_cam == "esq" else int(L * 0.06)
                fc = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),scale={sw}:{sh}:flags=lanczos{grade},"
                    f"crop={L}:{A}:{crop_x}:{crop_y}[pres];"
                    f"[1:v]scale=820:-2:flags=lanczos,pad=iw+6:ih+6:3:3:color={bhex}[crd];"
                    f"[pres][crd]overlay={card_x}:(H-h)/2[comp];"
                    f"[comp][2:v]overlay=0:0,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
                )
                subprocess.run([
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-ss", f"{src_ss:.3f}", "-t", f"{dur * spd + 0.15:.3f}", "-i", str(src_p),
                    *in_card, "-i", str(fl_png),
                    "-filter_complex", fc, "-map", "[v]", "-an",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-r", str(FPS), "-t", f"{dur:.3f}", str(out_mp4)
                ], check=True)

        # --- MODO E: SPLIT 50/50 COMPARATIVO / VERSUS (9:16 Topo/Base ou 16:9 Lado a Lado!) ---
        elif mode == "split_50_50":
            sec_p = _resolver_caminho(base_dir, sc["arquivo_secundario"])
            sec_ss = float(sc.get("sec_inicio", 0.0))
            pts_m = 1.0 / spd
            if is_vert:
                mh = A // 2
                fc = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),scale={L}:{mh}:force_original_aspect_ratio=increase,crop={L}:{mh}[top];"
                    f"[1:v]setpts={pts_m:.5f}*(PTS-STARTPTS),scale={L}:{mh}:force_original_aspect_ratio=increase,crop={L}:{mh}[bot];"
                    f"[top][bot]vstack=inputs=2,drawbox=x=0:y={mh-2}:w={L}:h=4:color=0xE3C35F:t=fill,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
                )
            else:
                mw = L // 2
                fc = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),scale={mw}:{A}:force_original_aspect_ratio=increase,crop={mw}:{A}[esq];"
                    f"[1:v]setpts={pts_m:.5f}*(PTS-STARTPTS),scale={mw}:{A}:force_original_aspect_ratio=increase,crop={mw}:{A}[dir];"
                    f"[esq][dir]hstack=inputs=2,drawbox=x={mw-2}:y=0:w=4:h={A}:color=0xE3C35F:t=fill,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
                )
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", f"{src_ss:.3f}", "-t", f"{dur * spd + 0.15:.3f}", "-i", str(src_p),
                "-ss", f"{sec_ss:.3f}", "-t", f"{dur * spd + 0.15:.3f}", "-i", str(sec_p),
                "-filter_complex", fc, "-map", "[v]", "-an",
                "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-r", str(FPS), "-t", f"{dur:.3f}", str(out_mp4)
            ], check=True)

        # --- MODOS F/G/H: SPLIT CLÁSSICO, WIDE_FRAME E FULL_AIM ---
        else:
            cap = cv2.VideoCapture(str(src_p))
            W, H = int(cap.get(3)), int(cap.get(4))
            cap.release()
            pts_m = 1.0 / spd
            src_t = dur * spd + 0.15

            if mode == "split":
                c_h = par(A * float(sc["split_ratio"])) if "split_ratio" in sc else CAM_H
                j_h = A - c_h
                sp_use = _gerar_overlays(build_dir, perfil, split_y_override=c_h)[0] if c_h != CAM_H else sp_png
                cw, ch, cx_c, cy_c = _obter_cam_crop(sc, src_p, c_h, L, perfil, cam_cache)
                gw = par(min(W, H * L / j_h))
                max_gx = min(W - gw, max(0, cx_c - gw)) if cx_c > W * 0.55 else W - gw
                gx0 = par(max(0, min(max_gx, W * x0_p - gw / 2.0)))
                cam_f = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),"
                    f"crop={cw}:{ch}:{cx_c}:{cy_c},scale={L}:{c_h}:flags=lanczos,"
                    f"unsharp=3:3:0.45:3:3:0.0,eq=contrast=1.06:saturation=0.95,setsar=1[cam]"
                )
                jogo_f = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),"
                    f"crop={gw}:{H}:{gx0}:0,scale={L}:{j_h}:flags=lanczos{grade},"
                    f"scale=w='trunc({L}*{z_expr}/2)*2':h='trunc({j_h}*{z_expr}/2)*2':eval=frame:flags=bicubic,"
                    f"crop={L}:{j_h}:(iw-{L})/2:(ih-{j_h})/2,setsar=1[jogo]"
                )
                fc = f"{cam_f};{jogo_f};[cam][jogo]vstack=inputs=2[stk];[stk][1:v]overlay=0:0,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
                ov = sp_use
            elif mode in ("wide_frame", "curiosidade_showcase"):
                fw = perfil["layout"]["wide_frame_largura"]
                fh = par(fw * H / W)
                wy = int(sc.get("wide_y", perfil["layout"]["wide_frame_y"]))
                bhex = perfil["layout"]["wide_frame_borda_hex"]
                fc = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),split=2[vbg][vfg];"
                    f"[vbg]scale={L}:{A}:force_original_aspect_ratio=increase,crop={L}:{A},"
                    f"boxblur=32:3,eq=brightness=-0.26:contrast=1.15:saturation=0.50[bg];"
                    f"[vfg]scale={fw}:{fh}:flags=lanczos{grade},unsharp=3:3:0.45:3:3:0.0,"
                    f"scale=w='trunc({fw}*{z_expr}/2)*2':h='trunc({fh}*{z_expr}/2)*2':eval=frame:flags=bicubic,"
                    f"crop={fw}:{fh}:(iw-{fw})/2:(ih-{fh})/2,pad={fw+8}:{fh+8}:4:4:color={bhex}[fg];"
                    f"[bg][fg]overlay=(W-w)/2:{wy}[comp];"
                    f"[comp][1:v]overlay=0:0,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
                )
                ov = fl_png
            else:  # full_aim / motion
                if W / H >= L / A:
                    base_h = A
                    base_w = par(W * A / H)
                else:
                    base_w = L
                    base_h = par(H * L / W)
                x_expr = f"clip(iw*{xp_expr}-{L}/2\\,0\\,iw-{L})"
                fc = (
                    f"[0:v]setpts={pts_m:.5f}*(PTS-STARTPTS),"
                    f"scale={base_w}:{base_h}:flags=lanczos{grade},unsharp=3:3:0.35:3:3:0.0,"
                    f"scale=w='trunc({base_w}*{z_expr}/2)*2':h='trunc({base_h}*{z_expr}/2)*2':eval=frame:flags=bicubic,"
                    f"crop={L}:{A}:'{x_expr}':(ih-{A})/2[bg];"
                    f"[bg][1:v]overlay=0:0,fps={FPS},format=yuv420p{flash_f}{black_f}[v]"
                )
                ov = fl_png

            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error", "-ss", f"{src_ss:.3f}", "-t", f"{src_t:.3f}", "-i", str(src_p),
                "-i", str(ov), "-filter_complex", fc, "-map", "[v]", "-an",
                "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-r", str(FPS), "-t", f"{dur:.3f}", str(out_mp4),
            ], check=True)

        # Sobreposição de motion transparente opcional (ex.: ProRes 4444 .mov do HyperFrames)
        if sc.get("overlay_motion"):
            ov_mo = _resolver_caminho(base_dir, sc["overlay_motion"])
            tmp_ov = out_mp4.with_suffix(".ov.mp4")
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(out_mp4), "-i", str(ov_mo),
                "-filter_complex", f"[1:v]scale={L}:{A}[mo];[0:v][mo]overlay=0:0:shortest=1,format=yuv420p[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", str(tmp_ov)
            ], check=True)
            tmp_ov.replace(out_mp4)

        # Transição direcional rápida de entrada (whip_pan_h, whip_pan_v, zoom_warp)
        if sc.get("transicao_entrada"):
            apply_entry_transition(out_mp4, sc["transicao_entrada"], L, A, FPS)

        sig_p.write_text(assinatura, encoding="utf-8")
        seg_files.append(out_mp4)

    concat_txt = build_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.name}'" for p in seg_files) + "\n", encoding="utf-8")
    vid_concat = build_dir / "vid_concat.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(vid_concat)],
                   cwd=build_dir, check=True)

    # [2/4] Mixagem de Áudio
    print("[2/4] Mixando áudio (voz + trilha com ducking + SFX no pico + master -14 LUFS)...")
    total_n = int(round(total_dur * SR))
    voice_bus = np.zeros((total_n, 2), dtype=np.float32)
    fade_n = int(round((perfil["audio"]["fade_corte_voz_ms"] / 1000.0) * SR))

    for sc in cenas:
        if not sc.get("usar_audio_original", False) or sc.get("motion_spec"):
            continue
        out_s, out_e = float(sc["inicio"]), float(sc["fim"])
        dur = out_e - out_s
        src_p = _resolver_caminho(base_dir, sc["arquivo"])
        if src_p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            continue
        pcm = _extrair_stereo(src_p, float(sc.get("src_inicio", 0.0)), dur, SR, float(sc.get("speed", 1.0)))
        fn = min(fade_n, len(pcm) // 4)
        if fn > 0:
            r_in = np.linspace(0.0, 1.0, fn, dtype=np.float32)[:, None]
            pcm[:fn] *= r_in
            pcm[-fn:] *= r_in[::-1]
        if sc.get("fade_out_audio_s"):
            fo = min(len(pcm), int(round(float(sc["fade_out_audio_s"]) * SR)))
            pcm[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None] ** 1.3
        i0 = int(round(out_s * SR))
        ln = min(len(pcm), total_n - i0)
        voice_bus[i0:i0 + ln] += pcm[:ln] * float(sc.get("ganho_audio", 1.0))

    for nb in plano.get("blocos_narracao", []):
        arq_n = _resolver_caminho(base_dir, nb["arquivo"])
        dur_n = float(nb["fim"]) - float(nb["inicio"])
        pcm_n = _extrair_stereo(arq_n, float(nb.get("src_inicio", 0.0)), dur_n, SR, 1.0)
        act = pcm_n.mean(axis=1)
        act = act[np.abs(act) > 0.015]
        if len(act) > 500:
            alvo = 10 ** (perfil["narracao"]["rms_ativo_alvo_dbfs"] / 20.0)
            pcm_n *= alvo / (float(np.sqrt(np.mean(act ** 2))) + 1e-9)
        i0 = int(round(float(nb["inicio"]) * SR))
        ln = min(len(pcm_n), total_n - i0)
        voice_bus[i0:i0 + ln] = pcm_n[:ln]

    if not plano.get("blocos_narracao"):
        act_v = voice_bus.mean(axis=1)
        act_v = act_v[np.abs(act_v) > 0.015]
        if len(act_v) > 1000:
            voice_bus *= (10 ** (-14.5 / 20.0)) / (float(np.sqrt(np.mean(act_v ** 2))) + 1e-9)

    mcfg = plano.get("musica", {"estilo": "action"})
    estilo_m = mcfg.get("estilo", "action")
    if estilo_m == "none":
        music = np.zeros((total_n, 2), dtype=np.float32)
    elif mcfg.get("arquivo"):
        arq_m = _resolver_caminho(base_dir, mcfg["arquivo"])
        music = _extrair_stereo(arq_m, float(mcfg.get("src_inicio", 0.0)), total_dur, SR, 1.0)
    elif estilo_m == "horror":
        music = synth_horror_score(total_dur)
    else:
        music = synth_action_music(total_dur, bpm=float(mcfg.get("bpm", 118.0)))

    t_arr = np.linspace(0, total_dur, total_n, endpoint=False)
    env_m = np.ones(total_n, dtype=np.float32) * (10 ** (float(mcfg.get("ganho_livre_db", -2.0)) / 20.0))
    entrar_em = float(mcfg.get("entrar_em_s", 0.0))
    if entrar_em > 0:
        env_m[t_arr < entrar_em] = 0.0
        fi = (t_arr >= entrar_em) & (t_arr < entrar_em + 0.30)
        env_m[fi] *= (t_arr[fi] - entrar_em) / 0.30

    duck_gain = 10 ** (perfil["audio"]["ducking_sob_fala_db"] / 20.0)
    for leg in plano.get("legendas", []):
        m = (t_arr >= max(0.0, float(leg["inicio"]) - 0.08)) & (t_arr <= min(total_dur, float(leg["fim"]) + 0.12))
        env_m[m] = np.minimum(env_m[m], duck_gain)
    for dip in plano.get("dips_musica", []):
        m = (t_arr >= float(dip["inicio"])) & (t_arr <= float(dip["fim"]))
        env_m[m] = 10 ** (float(dip.get("db", perfil["audio"]["dip_pre_climax_db"])) / 20.0)
    for bsm in plano.get("blocos_sem_musica", []):
        env_m[(t_arr >= float(bsm["inicio"])) & (t_arr <= float(bsm["fim"]))] = 0.0

    win = int(0.14 * SR)
    env_m = np.convolve(env_m, np.ones(win, dtype=np.float32) / win, mode="same")
    for bsm in plano.get("blocos_sem_musica", []):
        s_z, e_z = float(bsm["inicio"]) + 0.15, float(bsm["fim"]) - 0.15
        if e_z > s_z:
            env_m[(t_arr >= s_z) & (t_arr <= e_z)] = 0.0
    if mcfg.get("fade_out_final_s", 0.0) > 0:
        fos = float(mcfg["fade_out_final_s"])
        fo = t_arr >= (total_dur - fos)
        env_m[fo] *= np.clip((total_dur - t_arr[fo]) / fos, 0.0, 1.0) ** 1.4
    music *= env_m[:, None]

    sfx_bus = np.zeros((total_n, 2), dtype=np.float32)
    for item in plano.get("sfx", []):
        buf, pico_s, modo_al = build_sfx_item(item)
        t_ev = float(item["tempo"])
        t_ini = (t_ev - pico_s) if modo_al == "pico" else t_ev
        i0 = int(round(t_ini * SR))
        if i0 < 0:
            buf = buf[-i0:]
            i0 = 0
        ln = min(len(buf), total_n - i0)
        if ln > 0:
            sfx_bus[i0:i0 + ln] += buf[:ln]

    mix_wav = build_dir / "mix_raw.wav"
    write_wav(mix_wav, voice_bus + music + sfx_bus, SR)

    lufs_t = perfil["audio"]["lufs_alvo"]
    tp_t = perfil["audio"]["true_peak_dbtp"]
    lra_t = perfil["audio"]["lra_alvo"]
    r1 = subprocess.run(
        ["ffmpeg", "-i", str(mix_wav), "-af", f"loudnorm=I={lufs_t}:TP={tp_t}:LRA={lra_t}:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    ln = json.loads(r1.stderr[r1.stderr.rfind("{"):r1.stderr.rfind("}") + 1])
    mix_m4a = build_dir / "mix_master.m4a"
    ln_f = (
        f"loudnorm=I={lufs_t}:TP={tp_t}:LRA={lra_t}:"
        f"measured_I={ln['input_i']}:measured_LRA={ln['input_lra']}:"
        f"measured_TP={ln['input_tp']}:measured_thresh={ln['input_thresh']}:"
        f"offset={ln['target_offset']}:linear=true"
    )
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mix_wav), "-af", ln_f, "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), str(mix_m4a)], check=True)

    # [3/4] Exportação H.264 compatível yuv420p (com teto dinâmico de bitrate para caber sempre em limite_mb_upload!)
    print(f"[3/4] Queimando legendas ({plano.get('estilo_legenda', perfil['tipografia'].get('estilo_legenda_padrao'))}) e exportando MP4...")
    vcfg = perfil["video"]
    max_cfg_k = int(str(vcfg["maxrate"]).rstrip("kK"))
    orcamento_k = int((float(vcfg["limite_mb_upload"]) * 0.90 * 8192.0) / max(10.0, total_dur)) - 200
    eff_maxrate_k = min(max_cfg_k, max(1600, orcamento_k))
    eff_crf = max(int(vcfg["crf"]), 20 if eff_maxrate_k < 3500 else int(vcfg["crf"]))
    ver_mp4 = renders_dir / f"{plano.get('nome', 'video')}_v{nova_v:02d}.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(vid_concat), "-i", str(mix_m4a),
        "-vf", "ass=legenda.ass:fontsdir=fontes,format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", vcfg["codec"], "-profile:v", vcfg["profile"], "-level:v", vcfg["level"], "-pix_fmt", vcfg["pix_fmt"],
        "-colorspace", vcfg["colorspace"], "-color_primaries", vcfg["colorspace"], "-color_trc", vcfg["colorspace"],
        "-preset", "medium", "-crf", str(eff_crf), "-maxrate", f"{eff_maxrate_k}k", "-bufsize", f"{eff_maxrate_k * 2}k",
        "-r", str(FPS), "-c:a", "copy", "-movflags", "+faststart",
        "-t", f"{total_dur:.3f}", str(ver_mp4),
    ], cwd=build_dir, check=True)

    if plano.get("saida"):
        out_final = _resolver_caminho(base_dir, plano["saida"])
        out_final.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ver_mp4, out_final)
    else:
        out_final = ver_mp4

    # [4/4] Grade obrigatória de QA (adaptada para 9:16 ou 16:9!)
    print("[4/4] Gerando grade de inspeção qa_all_scenes.jpg e validando...")
    tw_qa, th_qa = (216, 384) if is_vert else (384, 216)
    thumbs = []
    for idx, sc in enumerate(cenas):
        cid = sc.get("id", f"s{idx+1:02d}")
        out_s, out_e = float(sc["inicio"]), float(sc["fim"])
        fb = float(sc.get("fade_out_black", 0.0))
        mid_t = max(out_s + 0.15, out_e - fb - 0.4) if fb > 0 else 0.5 * (out_s + out_e)
        th = build_dir / f"qa_{idx:02d}.jpg"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid_t:.2f}", "-i", str(out_final),
            "-vf", f"scale={tw_qa}:{th_qa}:flags=lanczos,drawtext=text='{cid} ({mid_t:.1f}s)':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.8",
            "-frames:v", "1", "-q:v", "2", str(th),
        ], check=True)
        thumbs.append(cv2.imread(str(th)))
    max_cols = 7 if is_vert else 4
    cols = min(max_cols, max(1, len(thumbs)))
    while len(thumbs) % cols:
        thumbs.append(np.zeros((th_qa, tw_qa, 3), dtype=np.uint8))
    grid = np.vstack([np.hstack(thumbs[r_i * cols:(r_i + 1) * cols]) for r_i in range(len(thumbs) // cols)])
    qa_jpg = renders_dir / f"qa_all_scenes_v{nova_v:02d}.jpg"
    cv2.imwrite(str(qa_jpg), grid, [cv2.IMWRITE_JPEG_QUALITY, 92])

    est["versao_render"] = nova_v
    est.setdefault("etapas", {})["render"] = "concluido"
    est["ultimo_video"] = str(out_final)
    est["ultimo_qa_grid"] = str(qa_jpg)
    est["atualizado_em"] = datetime.now().isoformat(timespec="seconds")
    gravar_json(tk_dir / "projeto.json", est)

    print(f"RENDER PRONTO: {out_final}\nGRADE QA     : {qa_jpg}")
    validar_arquivo(out_final, perfil)


# ================================================================ 11. VALIDADOR FINAL
def validar_arquivo(vid: Path, perfil: dict) -> bool:
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(vid)],
        capture_output=True, text=True, check=True,
    )
    meta = json.loads(pr.stdout)
    vs = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), None)
    aus = next((s for s in meta.get("streams", []) if s.get("codec_type") == "audio"), None)
    erros = []
    if not vs:
        erros.append("Sem trilha de vídeo")
    else:
        if (int(vs["width"]), int(vs["height"])) != (perfil["video"]["largura"], perfil["video"]["altura"]):
            erros.append(f"Resolução {vs['width']}x{vs['height']} != {perfil['video']['largura']}x{perfil['video']['altura']}")
        if vs.get("pix_fmt") != "yuv420p":
            erros.append(f"pix_fmt inválido '{vs.get('pix_fmt')}' (OBRIGATÓRIO yuv420p!)")
        if "4:4:4" in (vs.get("profile") or ""):
            erros.append(f"Profile inválido '{vs.get('profile')}'")
    if not aus:
        erros.append("Sem trilha de áudio")

    mb = vid.stat().st_size / (1024 * 1024)
    if mb > perfil["video"]["limite_mb_upload"]:
        erros.append(f"Tamanho {mb:.2f} MiB excede orçamento de upload ({perfil['video']['limite_mb_upload']} MiB)")

    dec = subprocess.run(["ffmpeg", "-v", "error", "-i", str(vid), "-f", "null", "-"], capture_output=True, text=True)
    if dec.returncode != 0 or dec.stderr.strip():
        erros.append(f"Erro de decodificação: {dec.stderr.strip()[:200]}")

    r_ln = subprocess.run(
        ["ffmpeg", "-i", str(vid), "-af", "loudnorm=I=-14:TP=-1.0:LRA=6:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    j0, j1 = r_ln.stderr.rfind("{"), r_ln.stderr.rfind("}") + 1
    lufs = float(json.loads(r_ln.stderr[j0:j1])["input_i"]) if j0 >= 0 else -99.0
    if abs(lufs - perfil["audio"]["lufs_alvo"]) > 1.8:
        erros.append(f"Loudness {lufs:.2f} LUFS fora da janela alvo ({perfil['audio']['lufs_alvo']} ± 1.8 LUFS)")

    dur = float(meta["format"]["duration"])
    status_str = "APROVADO ✓" if not erros else "REPROVADO ✗"
    print(f"[{status_str}] {vid.name} | {vs['width']}x{vs['height']} {vs.get('profile')} {vs.get('pix_fmt')} | "
          f"{dur:.2f}s | {mb:.2f} MiB | {lufs:.2f} LUFS")
    for e in erros:
        print(f"  ✗ {e}")
    return len(erros) == 0


def cmd_validar(a):
    ok = validar_arquivo(Path(a.video).resolve(), carregar_perfil(a.perfil))
    sys.exit(0 if ok else 1)


def main():
    _bootstrap()
    ap = argparse.ArgumentParser(prog="tarkov.py", description="Motor CLI v2 da skill editor-video-tarkov (9:16 & 16:9)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s_st = sub.add_parser("status", help="Mostra ou altera o estado _TARKOV/projeto.json")
    s_st.add_argument("pasta", nargs="?", default=".")
    s_st.add_argument("--iniciar")
    s_st.add_argument("--perfil", default="padrao_vertical")
    s_st.add_argument("--etapa", nargs="+")
    s_st.add_argument("--set", nargs=2, metavar=("CHAVE", "VALOR"))
    s_st.add_argument("--pendencia", nargs=2, metavar=("ETAPA", "TEXTO"))
    s_st.add_argument("--resolver", metavar="ID")
    s_st.set_defaults(f=cmd_status)

    s_el = sub.add_parser("escutar-live", help="Baixa o áudio de uma live/VOD e lista os picos mais altos em candidatos.txt")
    s_el.add_argument("url")
    s_el.add_argument("-o", "--saida", default="./saida_live")
    s_el.add_argument("--trechos", type=int, default=12)
    s_el.add_argument("--janela", type=int, default=5, help="Janela de análise em segundos")
    s_el.add_argument("--distancia", type=int, default=45, help="Distância mínima entre picos (s)")
    s_el.set_defaults(f=cmd_escutar_live)

    s_in = sub.add_parser("instalar", help="Cria o ambiente Python portátil e baixa os modelos necessários")
    s_in.set_defaults(f=cmd_instalar)

    s_bh = sub.add_parser("baixar-hd", help="Baixa vídeo fonte em 1080p real (yt-dlp -N 8)")
    s_bh.add_argument("url")
    s_bh.add_argument("-o", "--output", required=True)
    s_bh.add_argument("--max-altura", type=int, default=1080)
    s_bh.add_argument("--inicio", type=float, default=None)
    s_bh.add_argument("--fim", type=float, default=None)
    s_bh.set_defaults(f=cmd_baixar_hd)

    s_fg = sub.add_parser("folha-guia", help="Gera folha de contato com caixa ciano 9:16 central")
    s_fg.add_argument("video")
    s_fg.add_argument("-o", "--output", required=True)
    s_fg.add_argument("--inicio", type=float, default=None)
    s_fg.add_argument("--fim", type=float, default=None)
    s_fg.add_argument("--passo", type=float, default=0.0)
    s_fg.add_argument("--colunas", type=int, default=5)
    s_fg.add_argument("--max-quadros", type=int, default=35)
    s_fg.set_defaults(f=cmd_folha_guia)

    s_ac = sub.add_parser("achar-cam", help="Detecta webcam/rosto (YuNet + borda RGB, olhos a 35%%)")
    s_ac.add_argument("video")
    s_ac.add_argument("--perfil", default="padrao_vertical")
    s_ac.set_defaults(f=cmd_achar_cam)

    s_na = sub.add_parser("narrar", help="Gera narração neural PT-BR + EQ de estúdio + timestamps Whisper")
    s_na.add_argument("roteiro")
    s_na.add_argument("-o", "--output", required=True)
    s_na.add_argument("--perfil", default="padrao_vertical")
    s_na.add_argument("--modelo-whisper", default="small")
    s_na.set_defaults(f=cmd_narrar)

    s_pv = sub.add_parser("preparar-voz", help="Limpa áudio gravado pelo criador, corta retakes/pausas e gera narr_meta.json")
    s_pv.add_argument("audio")
    s_pv.add_argument("-o", "--output", required=True)
    s_pv.add_argument("--roteiro", default=None)
    s_pv.add_argument("--perfil", default="padrao_vertical")
    s_pv.add_argument("--pausa", type=float, default=0.16)
    s_pv.add_argument("--loop", action="store_true", default=True)
    s_pv.add_argument("--modelo-whisper", default="small")
    s_pv.set_defaults(f=cmd_preparar_voz)

    s_gm = sub.add_parser("gerar-motion", help="Renderiza cena HTML5/CSS3/SVG (triangulacao_mapa, dossie_card, timeline_passos, barras, cta)")
    s_gm.add_argument("spec")
    s_gm.add_argument("-o", "--output", required=True)
    s_gm.set_defaults(f=cmd_gerar_motion)

    s_ga = sub.add_parser("ganchos", help="Consulta as 100 matrizes do banco de ganchos (hooks.json) embutido na skill")
    s_ga.add_argument("--familia", default=None)
    s_ga.add_argument("--busca", default=None)
    s_ga.add_argument("--top", type=int, default=8)
    s_ga.add_argument("--listar-familias", action="store_true")
    s_ga.set_defaults(f=cmd_ganchos)

    s_po = sub.add_parser("polaroid", help="Gera pilha de evidências Polaroid inclinadas com ruído 2004")
    s_po.add_argument("config")
    s_po.add_argument("-o", "--output", required=True)
    s_po.set_defaults(f=cmd_polaroid)

    s_ar = sub.add_parser("analisar-ref", help="Mede FPS, split, cortes, fluxo óptico e LUFS de referência")
    s_ar.add_argument("video")
    s_ar.set_defaults(f=cmd_analisar_ref)

    s_re = sub.add_parser("renderizar", help="Renderiza plano.json (9:16 ou 16:9, splits, motions, legendas interativas e QA)")
    s_re.add_argument("plano")
    s_re.set_defaults(f=cmd_renderizar)

    s_va = sub.add_parser("validar", help="Valida resolução, yuv420p, High, orçamento MiB, decode e -14 LUFS")
    s_va.add_argument("video")
    s_va.add_argument("--perfil", default="padrao_vertical")
    s_va.set_defaults(f=cmd_validar)

    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
