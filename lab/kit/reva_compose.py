#!/usr/bin/env python3
"""reva_compose.py - Deterministic Mixed-Media Code Video Editor for REVA.

Composites real footage (.mp4/.mov/.mkv), images (.png/.jpg/.webp), documents
(scanned PNGs, structured excerpt cards, HTML pages, and optional PDF via
pymupdf/pdftoppm), plus deterministic Three.js / HyperFrames HTML scenes into
one uniform-FPS, transition-synced, -14 LUFS broadcast MP4 via FFmpeg + Pillow.

CLI:
  python lab/kit/reva_compose.py init timeline.json --aspect 16:9
  python lab/kit/reva_compose.py render timeline.json --out out.mp4 --stills 0.5,4.0,7.5
"""
import argparse
import html as html_lib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

_XFADE_MODES = {
    "fade", "fadeblack", "fadewhite", "distance", "wipeleft", "wiperight",
    "wipeup", "wipedown", "slideleft", "slideright", "slideup", "slidedown",
    "smoothleft", "smoothright", "smoothup", "smoothdown", "dissolve",
}


def find_ffmpeg():
    """Locate ffmpeg executable on REVA_FFMPEG, PATH, or standard Windows paths."""
    for c in (
        os.environ.get("REVA_FFMPEG"),
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        shutil.which("ffmpeg"),
        shutil.which("ffmpeg.exe"),
    ):
        if c and os.path.exists(c):
            return os.path.abspath(c)
    raise RuntimeError("ffmpeg executable not found (set REVA_FFMPEG or install ffmpeg)")


def find_ffprobe():
    """Locate ffprobe executable alongside ffmpeg or on PATH."""
    for c in (
        os.environ.get("REVA_FFPROBE"),
        r"C:\ffmpeg\bin\ffprobe.exe",
        r"C:\Program Files\ffmpeg\bin\ffprobe.exe",
        shutil.which("ffprobe"),
        shutil.which("ffprobe.exe"),
    ):
        if c and os.path.exists(c):
            return os.path.abspath(c)
    return None


def find_browser():
    """Locate Edge or Chrome binary for rendering HTML/document cards."""
    for c in (
        os.environ.get("REVA_BROWSER"),
        shutil.which("msedge"),
        shutil.which("chrome"),
        shutil.which("google-chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ):
        if c and os.path.exists(c):
            return os.path.abspath(c)
    return None


def _run(cmd, cwd=None, timeout=600):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"command failed ({r.returncode}): {' '.join(cmd[:6])}\n{(r.stderr or r.stdout)[-1000:]}")
    return r


def probe_duration(path):
    """Return media duration in seconds via ffprobe."""
    fp = find_ffprobe()
    if fp:
        r = _run([fp, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path], timeout=30)
        try:
            v = float((r.stdout or "").strip())
            if v > 0:
                return v
        except ValueError:
            pass
    return 0.0


def _hex_rgb(hex_str, fallback=(17, 22, 29)):
    s = str(hex_str or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return fallback
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return fallback


def _font(size, bold=False):
    cands = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _wrap_text(draw, text, font, max_w):
    words = str(text or "").split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if draw.textlength(test, font=font) <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def _fit_plate(src_img, W, H, fit="cover", bg_rgb=(17, 22, 29), paper_rgb=(243, 241, 236), border_rgb=(200, 50, 62), tilt_deg=0.0):
    """Compose a source Pillow image onto a WxH plate in cover, contain, or editorial card framing."""
    im = src_img.convert("RGBA")
    sw, sh = im.size
    if fit == "cover":
        scale = max(W / max(1, sw), H / max(1, sh))
        nw, nh = max(2, int(round(sw * scale))), max(2, int(round(sh * scale)))
        resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
        left = max(0, (nw - W) // 2)
        top = max(0, (nh - H) // 2)
        cropped = resized.crop((left, top, left + W, top + H))
        bg = Image.new("RGBA", (W, H), bg_rgb + (255,))
        bg.alpha_composite(cropped)
        return bg.convert("RGB")

    if fit == "contain":
        bg = Image.new("RGBA", (W, H), bg_rgb + (255,))
        scale = min(W / max(1, sw), H / max(1, sh))
        nw, nh = max(2, int(round(sw * scale))), max(2, int(round(sh * scale)))
        resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
        bg.alpha_composite(resized, ((W - nw) // 2, (H - nh) // 2))
        return bg.convert("RGB")

    # Editorial framed card over studio paper
    base = Image.new("RGB", (W, H), paper_rgb)
    max_cw, max_ch = int(W * 0.78), int(H * 0.76)
    scale = min(max_cw / max(1, sw), max_ch / max(1, sh))
    cw, ch = max(20, int(round(sw * scale))), max(20, int(round(sh * scale)))
    card_inner = im.resize((cw, ch), Image.Resampling.LANCZOS)

    pad_b = max(4, min(W, H) // 160)
    card = Image.new("RGBA", (cw + 2 * pad_b, ch + 2 * pad_b), border_rgb + (255,))
    card_bg = Image.new("RGBA", (cw, ch), (255, 255, 255, 255))
    card_bg.alpha_composite(card_inner)
    card.paste(card_bg, (pad_b, pad_b))

    shadow = Image.new("RGBA", (card.width + 64, card.height + 64), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(shadow)
    sh_draw.rectangle([32, 36, 32 + card.width, 36 + card.height], fill=(15, 20, 28, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))

    if abs(tilt_deg) > 0.05:
        card = card.rotate(-tilt_deg, resample=Image.Resampling.BICUBIC, expand=True)
        shadow = shadow.rotate(-tilt_deg, resample=Image.Resampling.BICUBIC, expand=True)

    cx = (W - card.width) // 2
    cy = (H - card.height) // 2
    sx = (W - shadow.width) // 2
    sy = (H - shadow.height) // 2
    out = base.convert("RGBA")
    out.alpha_composite(shadow, (max(0, sx), max(0, sy)))
    out.alpha_composite(card, (max(0, cx), max(0, cy)))
    return out.convert("RGB")


def _draw_caption_overlay(path_png, W, H, caption, accent_rgb):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    font = _font(max(20, min(W, H) // 36), bold=True)
    text = str(caption).strip()
    tw = int(d.textlength(text, font=font))
    pad_x, pad_y = 24, 14
    x0, y0 = int(W * 0.05), int(H * 0.86)
    x1, y1 = min(W - int(W * 0.05), x0 + tw + pad_x * 2), y0 + int(font.size * 1.4) + pad_y * 2
    d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(17, 22, 29, 210))
    d.rectangle([x0, y0, x0 + 6, y1], fill=accent_rgb + (255,))
    d.text((x0 + pad_x, y0 + pad_y), text, fill=(248, 250, 252, 255), font=font)
    im.save(path_png, "PNG")


def _resolve_src(src, base_dir):
    if not src:
        return ""
    p = str(src)
    if os.path.isabs(p):
        return p
    return os.path.abspath(os.path.join(base_dir, p))


def _load_reva_track():
    import importlib.util

    cand = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reva_track.py")
    if not os.path.isfile(cand):
        raise RuntimeError("reva_track.py helper not found next to reva_compose.py")
    spec = importlib.util.spec_from_file_location("reva_track_mod", cand)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rasterize_pdf(pdf_path, page_num, tmp_dir):
    for mod_name in ("pymupdf", "fitz"):
        try:
            mod = __import__(mod_name)
            doc = mod.open(pdf_path)
            try:
                idx = max(0, min(len(doc) - 1, int(page_num) - 1))
                pix = doc[idx].get_pixmap(dpi=220)
                out = os.path.join(tmp_dir, "pdf_page.png")
                pix.save(out)
                return out
            finally:
                doc.close()
        except ImportError:
            continue

    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm:
        prefix = os.path.join(tmp_dir, "pdf_page")
        _run([pdftoppm, "-png", "-r", "220", "-f", str(page_num), "-l", str(page_num), "-singlefile", pdf_path, prefix])
        out = prefix + ".png"
        if os.path.exists(out):
            return out

    raise RuntimeError(
        f"PDF rasterization for {os.path.basename(pdf_path)!r} requires PyMuPDF (`pip install pymupdf`) "
        "or Poppler (`pdftoppm`), or convert the page to PNG first."
    )


def _render_doc_card_assets(shot, W, H, paper_rgb, accent_rgb, tmp_dir):
    """Build (card_rgb_png, hl_rgba_png, hl_box_norm) for inline editorial document excerpts."""
    kicker = str(shot.get("kicker") or "PRIMARY DOCUMENT")
    title = str(shot.get("title") or "Document Excerpt")
    excerpt = str(shot.get("excerpt") or "")
    source = str(shot.get("source") or "Archive")
    hl_text = str(shot.get("highlight_text") or "").strip()

    # Fast deterministic Pillow editorial document card at 2x scale
    SW, SH = W * 2, H * 2
    card_img = Image.new("RGBA", (SW, SH), paper_rgb + (255,))
    draw = ImageDraw.Draw(card_img)

    margin_x = int(SW * 0.10)
    top_y = int(SH * 0.13)
    box_w = SW - 2 * margin_x
    box_h = int(SH * 0.74)

    # Drop shadow + crisp bordered paper card
    shadow = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle([margin_x + 20, top_y + 24, margin_x + box_w + 20, top_y + box_h + 24], fill=(15, 20, 28, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    card_img.alpha_composite(shadow)

    pad_b = max(6, SW // 320)
    draw.rectangle([margin_x, top_y, margin_x + box_w, top_y + box_h], fill=(252, 250, 245, 255), outline=accent_rgb + (255,), width=pad_b)

    f_kick = _font(max(22, SH // 44), bold=True)
    f_title = _font(max(38, SH // 22), bold=True)
    f_body = _font(max(30, SH // 29), bold=False)
    f_src = _font(max(20, SH // 48), bold=True)

    pad = int(box_w * 0.065)
    cx = margin_x + pad
    cy = top_y + pad
    inner_w = box_w - 2 * pad

    draw.text((cx, cy), kicker.upper(), fill=accent_rgb + (255,), font=f_kick)
    cy += f_kick.size + 18

    for tline in _wrap_text(draw, title, f_title, inner_w)[:2]:
        draw.text((cx, cy), tline, fill=(24, 24, 27, 255), font=f_title)
        cy += int(f_title.size * 1.18)

    cy += 22
    draw.line([(cx, cy), (cx + inner_w, cy)], fill=(214, 211, 209, 255), width=3)
    cy += 34

    # Prepare translucent marker highlight layer aligning precisely over highlighted lines
    hl_layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    hl_draw = ImageDraw.Draw(hl_layer)
    hl_rgba = accent_rgb + (78,)
    line_step = int(f_body.size * 1.48)
    for bline in _wrap_text(draw, excerpt, f_body, inner_w)[:8]:
        if hl_text and (hl_text.lower() in bline.lower() or any(tok in bline.lower() for tok in hl_text.lower().split()[:3] if len(tok) > 3)):
            lw = int(draw.textlength(bline, font=f_body))
            hl_draw.rectangle([cx - 8, cy - 4, cx + lw + 10, cy + f_body.size + 10], fill=hl_rgba)
            hl_draw.rectangle([cx - 8, cy + f_body.size + 6, cx + lw + 10, cy + f_body.size + 12], fill=accent_rgb + (220,))
        draw.text((cx, cy), bline, fill=(39, 39, 42, 255), font=f_body)
        cy += line_step

    draw.text((cx, top_y + box_h - pad - f_src.size), f"Source: {source}", fill=(100, 116, 139, 255), font=f_src)

    base_png = os.path.join(tmp_dir, "doc_base.png")
    hl_png = os.path.join(tmp_dir, "doc_hl.png")
    card_img.convert("RGB").save(base_png, "PNG")
    hl_layer.resize((W, H), Image.Resampling.LANCZOS).save(hl_png, "PNG")
    return base_png, hl_png


def _render_motion_still_seg(ff, img_png, out_mp4, W, H, fps, dur, z0=1.0, z1=1.06, pan_x=0.0, pan_y=0.0, overlay_png=None, overlay_from=0.3, overlay_to=1.5):
    nframes = max(2, int(round(dur * fps)))
    den = max(1, nframes - 1)
    # Pre-upscale 2x so zoompan stays subpixel-smooth at target WxH
    z_expr = f"{z0:.4f}+({z1 - z0:.4f})*on/{den}"
    x_expr = f"iw/2-(iw/zoom/2)+({pan_x:.4f})*iw*on/{den}"
    y_expr = f"ih/2-(ih/zoom/2)+({pan_y:.4f})*ih*on/{den}"
    base_vf = (
        f"scale={W * 2}:{H * 2}:flags=bicubic,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={nframes}:s={W}x{H}:fps={fps}"
    )

    if overlay_png and os.path.exists(overlay_png):
        t0 = max(0.05, float(overlay_from))
        t1 = float(overlay_to)
        span = t1 - t0
        if span > 0.12 and dur > 0.35:
            t0 = min(t0, max(0.05, dur - 0.25))
            span = max(0.10, min(span, dur - t0 - 0.05))
            fc = (
                f"[0:v]{base_vf},split=2[b0][b1];"
                f"[b0]trim=duration={t0 + span:.3f},setpts=PTS-STARTPTS[pre];"
                f"[b1][1:v]overlay=0:0:shortest=1[lit];"
                f"[lit]trim=start={t0:.3f}:duration={max(0.15, dur - t0):.3f},setpts=PTS-STARTPTS[post];"
                f"[pre][post]xfade=transition=wiperight:duration={span:.3f}:offset={t0:.3f},fps={fps},format=yuv420p,setsar=1[v]"
            )
        else:
            fc = (
                f"[0:v]{base_vf}[bg];"
                f"[bg][1:v]overlay=0:0:shortest=1,format=yuv420p,setsar=1[v]"
            )
        cmd = [ff, "-hide_banner", "-v", "error", "-y", "-loop", "1", "-i", img_png, "-loop", "1", "-i", overlay_png, "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", "-r", str(fps), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", out_mp4]
    else:
        fc = f"{base_vf},format=yuv420p,setsar=1"
        cmd = [ff, "-hide_banner", "-v", "error", "-y", "-i", img_png, "-vf", fc, "-t", f"{dur:.3f}", "-r", str(fps), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", out_mp4]
    _run(cmd)


def _render_footage_seg(ff, src_mp4, out_mp4, shot, W, H, fps, bg_rgb, paper_rgb, accent_rgb, tmp_dir):
    trim_start = float(shot.get("trim_start") or 0.0)
    dur = float(shot.get("dur") or 0.0)
    if dur <= 0:
        avail = max(1.0, probe_duration(src_mp4) - trim_start)
        dur = min(5.0, avail)
    fit = str(shot.get("fit") or "cover").lower()
    bright = float(shot.get("brightness") or 0.0)
    contrast = float(shot.get("contrast") or 1.0)
    sat = float(shot.get("saturation") or 1.0)
    grade = f"eq=brightness={bright:.3f}:contrast={contrast:.3f}:saturation={sat:.3f}" if (abs(bright) > 1e-3 or abs(contrast - 1.0) > 1e-3 or abs(sat - 1.0) > 1e-3) else ""

    caption = shot.get("caption")
    cap_png = None
    if caption:
        cap_png = os.path.join(tmp_dir, "cap.png")
        _draw_caption_overlay(cap_png, W, H, caption, accent_rgb)

    if fit == "card":
        cw = int(W * 0.78) // 2 * 2
        ch = int(H * 0.76) // 2 * 2
        matte = Image.new("RGB", (W, H), paper_rgb)
        pad_b = max(4, min(W, H) // 160)
        d = ImageDraw.Draw(matte)
        bx0, by0 = (W - cw) // 2 - pad_b, (H - ch) // 2 - pad_b
        d.rectangle([bx0, by0, bx0 + cw + 2 * pad_b, by0 + ch + 2 * pad_b], fill=accent_rgb)
        matte_png = os.path.join(tmp_dir, "card_bg.png")
        matte.save(matte_png, "PNG")
        prep = f"scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch}"
        if grade:
            prep += "," + grade
        inputs = ["-loop", "1", "-t", f"{dur:.3f}", "-i", matte_png, "-ss", f"{trim_start:.3f}", "-t", f"{dur:.3f}", "-i", src_mp4]
        fc = f"[1:v]{prep}[fg];[0:v][fg]overlay=(W-w)/2:(H-h)/2[v0]"
        if cap_png:
            inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-i", cap_png]
            fc += f";[v0][2:v]overlay=0:0:shortest=1[v1]"
            out_lbl = "[v1]"
        else:
            out_lbl = "[v0]"
        fc += f";{out_lbl}fps={fps},format=yuv420p,setsar=1[vout]"
        cmd = [ff, "-hide_banner", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[vout]", "-t", f"{dur:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", out_mp4]
        _run(cmd)
        return dur

    if fit == "contain":
        bg_hex = "0x{:02x}{:02x}{:02x}".format(*bg_rgb)
        prep = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={bg_hex}"
    else:
        prep = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    if grade:
        prep += "," + grade

    if cap_png:
        fc = f"[0:v]{prep}[bg];[bg][1:v]overlay=0:0:shortest=1,fps={fps},format=yuv420p,setsar=1[vout]"
        cmd = [ff, "-hide_banner", "-v", "error", "-y", "-ss", f"{trim_start:.3f}", "-t", f"{dur:.3f}", "-i", src_mp4, "-loop", "1", "-t", f"{dur:.3f}", "-i", cap_png, "-filter_complex", fc, "-map", "[vout]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", out_mp4]
    else:
        cmd = [ff, "-hide_banner", "-v", "error", "-y", "-ss", f"{trim_start:.3f}", "-t", f"{dur:.3f}", "-i", src_mp4, "-vf", f"{prep},fps={fps},format=yuv420p,setsar=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", out_mp4]
    _run(cmd)
    return dur


def compose(spec, out_mp4, *, base_dir=None, stills=None):
    """Render a mixed-media timeline spec (video, image, document, html) to out_mp4."""
    ff = find_ffmpeg()
    base = os.path.abspath(base_dir or os.getcwd())
    W = int(spec.get("width") or 1920)
    H = int(spec.get("height") or 1080)
    fps = int(round(float(spec.get("fps") or 30)))
    bg_rgb = _hex_rgb(spec.get("bg") or "#11161d", (17, 22, 29))
    paper_rgb = _hex_rgb(spec.get("paper") or "#f3f1ec", (243, 241, 236))
    accent_rgb = _hex_rgb(spec.get("accent") or "#c8323e", (200, 50, 62))
    shots = spec.get("shots") or []
    if not shots:
        raise ValueError("timeline spec has no shots")

    out_abs = os.path.abspath(out_mp4)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="reva_cmp_") as tmp:
        seg_files = []
        seg_durs = []
        for idx, shot in enumerate(shots):
            stype = str(shot.get("type") or "image").lower()
            seg_dir = os.path.join(tmp, f"s{idx}")
            os.makedirs(seg_dir, exist_ok=True)
            seg_mp4 = os.path.join(seg_dir, "seg.mp4")

            if stype in ("video", "footage", "broll"):
                src = _resolve_src(shot.get("src"), base)
                if not src or not os.path.isfile(src):
                    raise FileNotFoundError(f"footage shot #{idx} not found: {shot.get('src')}")
                ov = shot.get("overlay")
                if isinstance(ov, dict) and ov.get("src"):
                    ov_src = _resolve_src(ov.get("src"), base)
                    if not os.path.isfile(ov_src):
                        raise FileNotFoundError(f"footage overlay #{idx} not found: {ov.get('src')}")
                    rt = _load_reva_track()
                    trim_s = float(shot.get("trim_start") or 0.0)
                    ov_dur = float(shot.get("dur") or 0.0) or None
                    if isinstance(ov.get("track"), str) and ov["track"]:
                        tpath = _resolve_src(ov["track"], base)
                        with open(tpath, encoding="utf-8-sig") as fp:
                            tdata = json.load(fp)
                    else:
                        at = ov.get("at") or [0.5, 0.7]
                        tdata = rt.track(src, anchor_norm=(float(at[0]), float(at[1])), trim_start=trim_s, dur=ov_dur)
                    tracked_mp4 = os.path.join(seg_dir, "tracked_src.mp4")
                    rt.overlay_tracked(
                        src, ov_src, tdata, tracked_mp4,
                        trim_start=trim_s,
                        dur=ov_dur,
                        scale=float(ov.get("scale") or 0.36),
                        anchor=str(ov.get("anchor") or "bottom-center"),
                        shadow=bool(ov.get("shadow", True)),
                    )
                    shot = {**shot, "trim_start": 0.0}
                    src = tracked_mp4
                dur = _render_footage_seg(ff, src, seg_mp4, shot, W, H, fps, bg_rgb, paper_rgb, accent_rgb, seg_dir)

            elif stype == "image":
                src = _resolve_src(shot.get("src"), base)
                if not src or not os.path.isfile(src):
                    raise FileNotFoundError(f"image shot #{idx} not found: {shot.get('src')}")
                if shot.get("cutout"):
                    rt = _load_reva_track()
                    cut_png = os.path.join(seg_dir, "cutout.png")
                    rt.cutout(src, cut_png, model=str(shot.get("cutout_model") or "u2net"))
                    src = cut_png
                dur = float(shot.get("dur") or 3.5)
                fit = str(shot.get("fit") or ("contain" if shot.get("cutout") else "cover")).lower()
                plate_bg = paper_rgb if shot.get("cutout") and not shot.get("bg") else _hex_rgb(shot.get("bg"), bg_rgb)
                with Image.open(src) as im:
                    plate = _fit_plate(im, W * 2, H * 2, fit=fit, bg_rgb=plate_bg, paper_rgb=paper_rgb, border_rgb=accent_rgb, tilt_deg=float(shot.get("tilt_deg") or 0.0))
                plate_png = os.path.join(seg_dir, "plate.png")
                plate.save(plate_png, "PNG")
                cap_png = None
                if shot.get("caption"):
                    cap_png = os.path.join(seg_dir, "cap.png")
                    _draw_caption_overlay(cap_png, W, H, shot["caption"], accent_rgb)
                _render_motion_still_seg(
                    ff, plate_png, seg_mp4, W, H, fps, dur,
                    z0=float(shot.get("zoom_from") or 1.0),
                    z1=float(shot.get("zoom_to") or 1.06),
                    pan_x=float(shot.get("pan_x") or 0.0),
                    pan_y=float(shot.get("pan_y") or 0.0),
                    overlay_png=cap_png,
                    overlay_from=0.0,
                    overlay_to=0.1,
                )

            elif stype in ("document", "doc"):
                dur = float(shot.get("dur") or 4.0)
                src = _resolve_src(shot.get("src"), base) if shot.get("src") else ""
                if src and src.lower().endswith((".html", ".htm")):
                    rr_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reva_render.py")
                    _run([sys.executable, rr_path, "video", src, "--out", seg_mp4, "--size", f"{W}x{H}", "--fps", str(fps)])
                    actual = probe_duration(seg_mp4)
                    if actual > 0:
                        dur = actual
                elif src:
                    if not os.path.isfile(src):
                        raise FileNotFoundError(f"document shot #{idx} not found: {shot.get('src')}")
                    img_src = _rasterize_pdf(src, int(shot.get("page") or 1), seg_dir) if src.lower().endswith(".pdf") else src
                    with Image.open(img_src) as im:
                        plate = _fit_plate(im, W * 2, H * 2, fit=str(shot.get("fit") or "card").lower(), bg_rgb=bg_rgb, paper_rgb=paper_rgb, border_rgb=accent_rgb)
                    plate_png = os.path.join(seg_dir, "doc_scan.png")
                    plate.save(plate_png, "PNG")
                    hl_png = None
                    hbox = shot.get("highlight_box")
                    if isinstance(hbox, (list, tuple)) and len(hbox) == 4:
                        hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                        hd = ImageDraw.Draw(hl)
                        rx, ry, rw, rh = map(float, hbox)
                        x0, y0 = int(rx * W), int(ry * H)
                        x1, y1 = int((rx + rw) * W), int((ry + rh) * H)
                        hd.rectangle([x0, y0, x1, y1], fill=accent_rgb + (80,))
                        hd.rectangle([x0, max(y0, y1 - 5), x1, y1], fill=accent_rgb + (225,))
                        hl_png = os.path.join(seg_dir, "doc_hl.png")
                        hl.save(hl_png, "PNG")
                    _render_motion_still_seg(
                        ff, plate_png, seg_mp4, W, H, fps, dur,
                        z0=float(shot.get("zoom_from") or 1.0),
                        z1=float(shot.get("zoom_to") or 1.08),
                        pan_x=float(shot.get("pan_x") or 0.0),
                        pan_y=float(shot.get("pan_y") or 0.0),
                        overlay_png=hl_png,
                        overlay_from=float(shot.get("highlight_from") or 0.4),
                        overlay_to=float(shot.get("highlight_to") or min(dur * 0.65, 1.8)),
                    )
                else:
                    base_png, hl_png = _render_doc_card_assets(shot, W, H, paper_rgb, accent_rgb, seg_dir)
                    _render_motion_still_seg(
                        ff, base_png, seg_mp4, W, H, fps, dur,
                        z0=float(shot.get("zoom_from") or 1.0),
                        z1=float(shot.get("zoom_to") or 1.06),
                        overlay_png=hl_png,
                        overlay_from=float(shot.get("highlight_from") or 0.4),
                        overlay_to=float(shot.get("highlight_to") or min(dur * 0.65, 1.8)),
                    )

            elif stype in ("html", "threejs", "hyperframes"):
                src = _resolve_src(shot.get("src"), base)
                if not src or not os.path.exists(src):
                    raise FileNotFoundError(f"HTML shot #{idx} not found: {shot.get('src')}")
                rr_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reva_render.py")
                _run([sys.executable, rr_path, "video", src, "--out", seg_mp4, "--size", f"{W}x{H}", "--fps", str(fps)])
                dur = probe_duration(seg_mp4) or float(shot.get("dur") or 3.0)
            else:
                raise ValueError(f"unsupported shot type #{idx}: {stype!r}")

            seg_files.append(seg_mp4)
            seg_durs.append(max(0.2, float(dur)))

        # Stitch video timeline with concat / xfade transitions
        cmd = [ff, "-hide_banner", "-v", "error", "-y"]
        for sf in seg_files:
            cmd += ["-i", sf]

        if len(seg_files) == 1:
            fc_lines = [f"[0:v]fps={fps},format=yuv420p,setsar=1[vout]"]
            total_dur = seg_durs[0]
        else:
            fc_lines = []
            cur = "0:v"
            cur_dur = seg_durs[0]
            for i in range(1, len(seg_files)):
                sh = shots[i]
                tr = str(sh.get("transition") or "cut").lower()
                td = float(sh.get("trans_dur") or 0.35) if tr != "cut" else 0.0
                if tr != "cut" and tr not in _XFADE_MODES:
                    tr = "fade"
                td = min(td, cur_dur * 0.4, seg_durs[i] * 0.4)
                out_tag = f"v{i}"
                if td <= 0.04:
                    fc_lines.append(f"[{cur}][{i}:v]concat=n=2:v=1:a=0[{out_tag}]")
                    cur_dur += seg_durs[i]
                else:
                    off = max(0.0, cur_dur - td)
                    fc_lines.append(f"[{cur}][{i}:v]xfade=transition={tr}:duration={td:.3f}:offset={off:.3f}[{out_tag}]")
                    cur_dur = off + seg_durs[i]
                cur = out_tag
            fc_lines.append(f"[{cur}]fps={fps},format=yuv420p,setsar=1[vout]")
            total_dur = cur_dur

        # Mix optional audio tracks (voice, sfx.wav, ambient bed)
        aud = spec.get("audio") or {}
        aud_inputs = []
        for k, def_gain in (("voice", 1.0), ("sfx", 0.9), ("bed", 0.16)):
            ap_raw = aud.get(k)
            if ap_raw:
                ap_abs = _resolve_src(ap_raw, base)
                if os.path.isfile(ap_abs):
                    gain = float(aud.get(f"{k}_gain") if aud.get(f"{k}_gain") is not None else def_gain)
                    aud_inputs.append((len(seg_files) + len(aud_inputs), ap_abs, gain))
                    cmd += ["-i", ap_abs]

        if aud_inputs:
            amix_tags = []
            for aidx, _ap, gain in aud_inputs:
                tag = f"a{aidx}"
                fc_lines.append(f"[{aidx}:a]aresample=48000,apad=whole_dur={total_dur:.3f},atrim=duration={total_dur:.3f},volume={gain:.3f}[{tag}]")
                amix_tags.append(f"[{tag}]")
            mix_expr = "".join(amix_tags) + (f"amix=inputs={len(amix_tags)}:duration=first:normalize=0" if len(amix_tags) > 1 else "anull")
            if aud.get("loudnorm", True):
                mix_expr += ",loudnorm=I=-14:TP=-0.6:LRA=11"
            fc_lines.append(f"{mix_expr}[aout]")
            maps = ["-map", "[vout]", "-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
        else:
            maps = ["-map", "[vout]", "-an"]

        cmd += ["-filter_complex", ";".join(fc_lines), *maps, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_abs]
        _run(cmd, timeout=900)

    rendered_stills = []
    if stills:
        out_dir = os.path.dirname(out_abs)
        for idx, tok in enumerate(stills):
            sp = os.path.join(out_dir, f"out_{idx}.png")
            _run([ff, "-hide_banner", "-v", "error", "-y", "-ss", str(float(tok)), "-i", out_abs, "-frames:v", "1", sp], timeout=30)
            rendered_stills.append(sp)

    return {"out_mp4": out_abs, "duration_sec": round(total_dur, 3), "shots": len(shots), "stills": rendered_stills}


def build_sample_timeline(width=1920, height=1080):
    """Build a starter timeline.json demonstrating footage, image, and document editing."""
    return {
        "width": width,
        "height": height,
        "fps": 30,
        "bg": "#11161d",
        "paper": "#f3f1ec",
        "accent": "#c8323e",
        "shots": [
            {
                "type": "document",
                "kicker": "Clause 25.3.2 / Reference",
                "title": "Seismic Stirrup Hook Anchorage",
                "excerpt": "Closed hoops require 135-degree seismic hooks with at least 6db or 75 mm straight extension anchored inside the confined core.",
                "source": "SNI 2847 / ACI 318",
                "highlight_text": "135-degree seismic hooks",
                "dur": 3.5,
                "zoom_from": 1.0,
                "zoom_to": 1.06,
            }
        ],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("init", help="write starter timeline.json")
    pi.add_argument("timeline")
    pi.add_argument("--aspect", default="16:9", choices=("16:9", "9:16"))

    pr = sub.add_parser("render", help="composite timeline.json into out.mp4")
    pr.add_argument("timeline")
    pr.add_argument("--out", default="out.mp4")
    pr.add_argument("--stills", default="", help="comma-separated timestamps to also dump out_0.png..")
    pr.add_argument("--json", action="store_true")

    a = ap.parse_args(argv)
    if a.cmd == "init":
        w, h = (1080, 1920) if a.aspect == "9:16" else (1920, 1080)
        os.makedirs(os.path.dirname(os.path.abspath(a.timeline)), exist_ok=True)
        with open(a.timeline, "w", encoding="utf-8") as fp:
            json.dump(build_sample_timeline(w, h), fp, indent=2)
            fp.write("\n")
        print(f"wrote starter timeline -> {os.path.abspath(a.timeline)}")
        return

    with open(a.timeline, encoding="utf-8-sig") as fp:
        spec = json.load(fp)
    stills = [x.strip() for x in a.stills.split(",") if x.strip()] if a.stills else None
    res = compose(spec, a.out, base_dir=os.path.dirname(os.path.abspath(a.timeline)), stills=stills)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"composed {res['shots']} shot(s) ({res['duration_sec']}s) -> {res['out_mp4']}")


if __name__ == "__main__":
    main()
