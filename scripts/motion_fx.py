"""Motor de Motion Graphics, Câmera Inteligente (YuNet Face-Lock), PiP Arredondado e Transições.

Inspirado e calibrado pelas medições reais do vídeo de referência W7E7Ln0z6aY (Lucas Leite, 30 fps):
- Curvas não-lineares (ease_out, expo_out, power4_in, back_out).
- Rastreio de rosto YuNet com olhos cravados em 35% da altura útil e suavização exponencial.
- PiP arredondado com borda iluminada e sombra projetada (para React em 9:16 e 16:9).
- Gerador procedural em OpenCV super-amostrado de cards de vidro, timelines, barras de dados e CTA digitando.
- Transições direcionais (whip_pan_h, whip_pan_v, zoom_warp) com desfoque de movimento real.
"""
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np


# ================================================================ CURVAS DE ANIMAÇÃO (0..1 -> 0..1)
def ease_power3_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 1.0 - (1.0 - u) ** 3


def ease_expo_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 1.0 if u >= 0.999 else 1.0 - (2.0 ** (-10.0 * u))


def ease_power4_in(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u ** 4


def ease_back_out(u: float, s: float = 1.45) -> float:
    u = max(0.0, min(1.0, u)) - 1.0
    return u * u * ((s + 1.0) * u + s) + 1.0


def hex_to_bgr(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    if len(h) != 6:
        return (95, 195, 227)  # Dourado destaque #E3C35F em BGR
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b, g, r)


def draw_rounded_rect(img: np.ndarray, x0: int, y0: int, x1: int, y1: int, r: int, color, thickness: int = -1):
    r = max(2, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    if thickness < 0:
        cv2.rectangle(img, (x0 + r, y0), (x1 - r, y1), color, -1)
        cv2.rectangle(img, (x0, y0 + r), (x1, y1 - r), color, -1)
        for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)]:
            cv2.circle(img, (cx, cy), r, color, -1, cv2.LINE_AA)
    else:
        cv2.line(img, (x0 + r, y0), (x1 - r, y0), color, thickness, cv2.LINE_AA)
        cv2.line(img, (x0 + r, y1), (x1 - r, y1), color, thickness, cv2.LINE_AA)
        cv2.line(img, (x0, y0 + r), (x0, y1 - r), color, thickness, cv2.LINE_AA)
        cv2.line(img, (x1, y0 + r), (x1, y1 - r), color, thickness, cv2.LINE_AA)
        cv2.ellipse(img, (x0 + r, y0 + r), (r, r), 180, 0, 90, color, thickness, cv2.LINE_AA)
        cv2.ellipse(img, (x1 - r, y0 + r), (r, r), 270, 0, 90, color, thickness, cv2.LINE_AA)
        cv2.ellipse(img, (x1 - r, y1 - r), (r, r), 0, 0, 90, color, thickness, cv2.LINE_AA)
        cv2.ellipse(img, (x0 + r, y1 - r), (r, r), 90, 0, 90, color, thickness, cv2.LINE_AA)


def _open_writer_pipe(out_mp4: Path, w: int, h: int, fps: int):
    return subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ], stdin=subprocess.PIPE)


# ================================================================ 1. TRAVA NO ROSTO YUNET (OLHOS A 35%)
def render_face_locked_clip(
    src_mp4: Path, out_mp4: Path, yunet_onnx: Path,
    ss: float, dur: float, speed: float, out_w: int, out_h: int, fps: int = 30, zoom: float = 1.25
) -> Path:
    """Rastreia o rosto quadro a quadro com suavização exponencial, mantendo os olhos em 35% de out_h."""
    tmp_slice = out_mp4.with_suffix(".rawslice.mp4")
    pts_m = 1.0 / speed
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{ss:.3f}", "-t", f"{dur * speed + 0.12:.3f}", "-i", str(src_mp4),
        "-vf", f"setpts={pts_m:.5f}*(PTS-STARTPTS),fps={fps}",
        "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-t", f"{dur:.3f}", str(tmp_slice)
    ], check=True)

    cap = cv2.VideoCapture(str(tmp_slice))
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    esc = 640.0 / max(1, W)
    det = cv2.FaceDetectorYN.create(str(yunet_onnx), "", (640, int(H * esc)), 0.70) if yunet_onnx.exists() else None

    # Calcula janela de recorte mantendo proporção de saída com margem de zoom
    if W / H > out_w / out_h:
        base_h = H
        base_w = H * out_w / out_h
    else:
        base_w = W
        base_h = W * out_h / out_w
    cw = max(64, int((base_w / max(1.02, zoom)) // 2 * 2))
    ch = max(64, int((base_h / max(1.02, zoom)) // 2 * 2))

    cx_smooth, cy_smooth = W / 2.0, H * 0.42
    proc = _open_writer_pipe(out_mp4, out_w, out_h, fps)
    f_idx = 0
    last_target = (cx_smooth, cy_smooth)

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if det is not None and f_idx % 2 == 0:
            _, faces = det.detect(cv2.resize(frame, (640, int(H * esc))))
            if faces is not None and len(faces) > 0:
                best = max(faces, key=lambda r: r[2] * r[3])
                if best[14] >= 0.70:
                    fx, fy, fw, fh = [float(v) / esc for v in best[:4]]
                    # Olhos ficam ~38% abaixo do topo da caixa YuNet; queremos eles em 35% da altura de saída!
                    eye_x = fx + fw * 0.50
                    eye_y = fy + fh * 0.38
                    last_target = (eye_x, eye_y + ch * (0.50 - 0.35))
        # Suavização exponencial macia (sem tranco!)
        alpha = 0.14 if f_idx > 0 else 1.0
        cx_smooth += alpha * (last_target[0] - cx_smooth)
        cy_smooth += alpha * (last_target[1] - cy_smooth)

        x0 = int(round(max(0.0, min(W - cw, cx_smooth - cw / 2.0))))
        y0 = int(round(max(0.0, min(H - ch, cy_smooth - ch / 2.0))))
        crop = frame[y0:y0 + ch, x0:x0 + cw]
        resized = cv2.resize(crop, (out_w, out_h), interpolation=cv2.INTER_LANCZOS4)
        proc.stdin.write(resized.tobytes())
        f_idx += 1

    cap.release()
    proc.stdin.close()
    proc.wait()
    tmp_slice.unlink(missing_ok=True)
    return out_mp4


# ================================================================ 2. PIP ARREDONDADO COM SOMBRA (REACT)
def render_react_pip_clip(
    bg_mp4: Path, cam_src: Path, cam_crop: list[int], out_mp4: Path,
    cam_ss: float, dur: float, speed: float, out_w: int, out_h: int, fps: int = 30,
    pip_pos: str = "topo_esq", pip_escala: float = 0.28, cor_borda_hex: str = "#E3C35F"
) -> Path:
    """Compõe webcam arredondada com borda brilhante e sombra projetada sobre o vídeo principal já renderizado."""
    cw, ch, cx, cy = cam_crop
    pw = int(round(out_w * pip_escala)) // 2 * 2
    ph = int(round(pw * (0.82 if out_h > out_w else 0.68))) // 2 * 2

    # Ajusta recorte da webcam para a proporção da janela PiP mantendo o centro
    src_ratio = pw / ph
    if cw / ch > src_ratio:
        ncw = int(ch * src_ratio) // 2 * 2
        cx += (cw - ncw) // 2
        cw = ncw
    else:
        nch = int(cw / src_ratio) // 2 * 2
        cy += (ch - nch) // 2
        ch = nch

    tmp_cam = out_mp4.with_suffix(".pipcam.mp4")
    pts_m = 1.0 / speed
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{cam_ss:.3f}", "-t", f"{dur * speed + 0.12:.3f}", "-i", str(cam_src),
        "-vf", f"setpts={pts_m:.5f}*(PTS-STARTPTS),crop={cw}:{ch}:{cx}:{cy},scale={pw}:{ph}:flags=lanczos,fps={fps}",
        "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "15", "-t", f"{dur:.3f}", str(tmp_cam)
    ], check=True)

    # Coordenadas seguras (fugindo dos ícones direitos e legendas inferiores no 9:16!)
    is_vert = out_h > out_w
    margem_x = 44 if is_vert else 56
    pos_map = {
        "topo_esq":    (margem_x, 132 if is_vert else 52),
        "topo_dir":    (out_w - pw - (76 if is_vert else margem_x), 132 if is_vert else 52),
        "topo_centro": ((out_w - pw) // 2, 124 if is_vert else 44),
        "base_esq":    (margem_x, out_h - ph - (430 if is_vert else 64)),
        "base_dir":    (out_w - pw - margem_x, out_h - ph - (430 if is_vert else 64)),
    }
    px, py = pos_map.get(pip_pos, pos_map["topo_esq" if is_vert else "base_esq"])

    # Pré-calcula máscara arredondada anti-aliased, borda e sombra
    rad = max(16, int(min(pw, ph) * 0.11))
    mask_hi = np.zeros((ph * 2, pw * 2), dtype=np.uint8)
    draw_rounded_rect(mask_hi, 0, 0, pw * 2 - 1, ph * 2 - 1, rad * 2, 255, -1)
    mask = cv2.resize(mask_hi, (pw, ph), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    border_hi = np.zeros((ph * 2, pw * 2, 4), dtype=np.uint8)
    bgr = hex_to_bgr(cor_borda_hex)
    draw_rounded_rect(border_hi, 3, 3, pw * 2 - 4, ph * 2 - 4, rad * 2, (*bgr, 255), 6)
    border_rgba = cv2.resize(border_hi, (pw, ph), interpolation=cv2.INTER_AREA)
    b_alpha = border_rgba[:, :, 3:4].astype(np.float32) / 255.0
    b_rgb = border_rgba[:, :, :3].astype(np.float32)

    pad_s = 32
    sh_canvas = np.zeros((ph + 2 * pad_s, pw + 2 * pad_s), dtype=np.float32)
    sh_canvas[pad_s:pad_s + ph, pad_s:pad_s + pw] = mask
    sh_blur = cv2.GaussianBlur(sh_canvas, (35, 35), 12) * 0.68

    cap_bg = cv2.VideoCapture(str(bg_mp4))
    cap_cm = cv2.VideoCapture(str(tmp_cam))
    proc = _open_writer_pipe(out_mp4, out_w, out_h, fps)
    last_cm = np.zeros((ph, pw, 3), dtype=np.uint8)

    f_idx = 0
    while True:
        ok_b, f_bg = cap_bg.read()
        if not ok_b:
            break
        ok_c, f_cm = cap_cm.read()
        if ok_c:
            last_cm = f_cm

        # Animação sutil de entrada pop nos primeiros 12 frames (0.4s expo_out)
        u_in = ease_expo_out(min(1.0, (f_idx + 1) / 12.0))
        dy_in = int(round((1.0 - u_in) * 24))
        cur_y = max(0, min(out_h - ph, py + dy_in))

        # Aplica sombra projetada (+8, +12)
        sx0, sy0 = px + 8 - pad_s, cur_y + 12 - pad_s
        yy0, xx0 = max(0, sy0), max(0, sx0)
        yy1, xx1 = min(out_h, sy0 + ph + 2 * pad_s), min(out_w, sx0 + pw + 2 * pad_s)
        if yy1 > yy0 and xx1 > xx0:
            s_slice = sh_blur[yy0 - sy0:yy1 - sy0, xx0 - sx0:xx1 - sx0, None]
            f_bg[yy0:yy1, xx0:xx1] = (f_bg[yy0:yy1, xx0:xx1].astype(np.float32) * (1.0 - s_slice * u_in)).astype(np.uint8)

        # Compõe webcam arredondada + borda iluminada
        roi = f_bg[cur_y:cur_y + ph, px:px + pw].astype(np.float32)
        m3 = (mask[:, :, None]) * u_in
        comp = roi * (1.0 - m3) + last_cm.astype(np.float32) * m3
        ba = b_alpha * u_in
        comp = comp * (1.0 - ba) + b_rgb * ba
        f_bg[cur_y:cur_y + ph, px:px + pw] = np.clip(comp, 0, 255).astype(np.uint8)

        proc.stdin.write(f_bg.tobytes())
        f_idx += 1

    cap_bg.release()
    cap_cm.release()
    proc.stdin.close()
    proc.wait()
    tmp_cam.unlink(missing_ok=True)
    return out_mp4


# ================================================================ 3. TRANSIÇÕES COM DESFOQUE DE MOVIMENTO
def apply_entry_transition(clip_mp4: Path, tipo: str, out_w: int, out_h: int, fps: int = 30):
    """Aplica transição rápida de entrada (whip_pan_h, whip_pan_v ou zoom_warp) nos primeiros 9 quadros (~0.30s)."""
    cap = cv2.VideoCapture(str(clip_mp4))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    n_tr = min(9, len(frames) // 2)
    if n_tr < 3:
        return

    for i in range(n_tr):
        u = ease_expo_out((i + 1) / n_tr)
        rem = 1.0 - u
        f = frames[i]
        if tipo == "whip_pan_h":
            dx = int(round(rem * out_w * 0.42))
            shifted = np.roll(f, dx, axis=1)
            k = max(3, int(rem * 45) | 1)
            kernel = np.zeros((1, k), dtype=np.float32)
            kernel[0, :] = 1.0 / k
            frames[i] = cv2.filter2D(shifted, -1, kernel)
        elif tipo == "whip_pan_v":
            dy = int(round(rem * out_h * 0.38))
            shifted = np.roll(f, dy, axis=0)
            k = max(3, int(rem * 45) | 1)
            kernel = np.zeros((k, 1), dtype=np.float32)
            kernel[:, 0] = 1.0 / k
            frames[i] = cv2.filter2D(shifted, -1, kernel)
        elif tipo == "zoom_warp":
            sc = 1.0 + 0.38 * rem
            sw, sh = int(out_w * sc), int(out_h * sc)
            big = cv2.resize(f, (sw, sh), interpolation=cv2.INTER_LINEAR)
            x0, y0 = (sw - out_w) // 2, (sh - out_h) // 2
            crop = big[y0:y0 + out_h, x0:x0 + out_w]
            blur = cv2.GaussianBlur(crop, (0, 0), max(0.8, rem * 8.0))
            frames[i] = cv2.addWeighted(crop, 0.55, blur, 0.45 + 0.20 * rem, rem * 28.0)

    tmp = clip_mp4.with_suffix(".tr.mp4")
    proc = _open_writer_pipe(tmp, out_w, out_h, fps)
    for f in frames:
        proc.stdin.write(f.tobytes())
    proc.stdin.close()
    proc.wait()
    tmp.replace(clip_mp4)


# ================================================================ 4. GERADOR HTML5 + CSS3 + SVG VIA CHROME HEADLESS
def _find_node() -> str:
    import shutil
    n = shutil.which("node")
    if n:
        return n
    cand = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    for p in cand.glob("OpenJS.NodeJS*/node-*/node.exe"):
        return str(p)
    raise RuntimeError("Node.js não encontrado para render_html_motion.mjs")


def gerar_motion_clip(spec: dict, out_mp4: Path) -> Path:
    """Renderiza motion graphics de nível estúdio via HTML5 + CSS3 + SVG + fonte Montserrat real (UTF-8 completo)."""
    import json
    import shutil

    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    spec_file = out_mp4.with_suffix(".spec.json")
    spec_file.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    mjs = Path(__file__).resolve().parent / "render_html_motion.mjs"
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    node_bin = _find_node()

    subprocess.run([node_bin, str(mjs), str(spec_file), str(out_mp4), ffmpeg_bin], check=True)
    spec_file.unlink(missing_ok=True)
    return out_mp4
