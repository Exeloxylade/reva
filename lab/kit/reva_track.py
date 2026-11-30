#!/usr/bin/env python3
"""reva_track.py - Automated Motion Tracking, Subject Cutout (rembg), and Tracked Character Placement.

Avoids frame-by-frame manual inspection by tracking an anchor point from Frame 0
using OpenCV pyramidal Lucas-Kanade optical flow (`track.json`) and compositing
RGBA character cutouts/overlays with automatic contact shadows onto moving footage.

CLI:
  python lab/kit/reva_track.py track clip.mp4 --at 0.65,0.75 --out track.json
  python lab/kit/reva_track.py place clip.mp4 char_rgba.png --track track.json --out comp.mp4 --shadow
  python lab/kit/reva_track.py cutout photo.jpg cutout_rgba.png
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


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
    raise RuntimeError("ffmpeg executable not found")


def find_rembg_python():
    """Return a Python interpreter that has `rembg` installed (supports sibling Python 3.13)."""
    try:
        import importlib.util

        if importlib.util.find_spec("rembg") is not None:
            return sys.executable
    except Exception:
        pass

    local = os.environ.get("LOCALAPPDATA") or ""
    cands = [os.environ.get("REVA_REMBG_PYTHON")]
    if local:
        for ver in ("Python313", "Python312", "Python311", "Python310"):
            cands.append(os.path.join(local, "Programs", "Python", ver, "python.exe"))
    for p in cands:
        if p and os.path.isfile(p):
            r = subprocess.run([p, "-c", "import rembg"], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                return os.path.abspath(p)
    return None


def cutout(src_img, out_png, *, model="u2net", alpha_matting=False):
    """Remove background from an image using `rembg` (CPU ONNX) and save transparent RGBA PNG."""
    src_abs = os.path.abspath(src_img)
    out_abs = os.path.abspath(out_png)
    if not os.path.isfile(src_abs):
        raise FileNotFoundError(f"source image not found: {src_img}")
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    part = out_abs + ".part.png"

    try:
        from rembg import new_session, remove  # type: ignore

        with open(src_abs, "rb") as fp:
            raw = fp.read()
        sess = new_session(model)
        out_bytes = remove(raw, session=sess, alpha_matting=bool(alpha_matting))
        with open(part, "wb") as fp:
            fp.write(out_bytes)
        os.replace(part, out_abs)
        return out_abs
    except ImportError:
        py_bin = find_rembg_python()
        if not py_bin:
            raise RuntimeError("rembg is not installed (run `pip install rembg[cpu]` in Python 3.10-3.13)")
        code = (
            "import sys; from rembg import new_session, remove; "
            "s = new_session(sys.argv[3]); "
            "raw = open(sys.argv[1], 'rb').read(); "
            "open(sys.argv[2], 'wb').write(remove(raw, session=s, alpha_matting=(sys.argv[4]=='1')))"
        )
        r = subprocess.run(
            [py_bin, "-c", code, src_abs, part, str(model), "1" if alpha_matting else "0"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
        if r.returncode != 0 or not os.path.isfile(part):
            raise RuntimeError(f"rembg failed ({r.returncode}):\n{(r.stderr or r.stdout)[-800:]}")
        os.replace(part, out_abs)
        return out_abs


def _seed_features(gray, cx, cy, W, H, max_corners=80, box_norm=None):
    import cv2

    mask = np.zeros_like(gray)
    if box_norm and len(box_norm) == 4:
        bx, by, bw, bh = map(float, box_norm)
        x0 = max(0, int(bx * W))
        y0 = max(0, int(by * H))
        x1 = min(W, int((bx + bw) * W))
        y1 = min(H, int((by + bh) * H))
    else:
        rad = max(32, int(min(W, H) * 0.22))
        x0, y0 = max(0, int(cx - rad)), max(0, int(cy - rad))
        x1, y1 = min(W, int(cx + rad)), min(H, int(cy + rad))
    if x1 > x0 + 4 and y1 > y0 + 4:
        mask[y0:y1, x0:x1] = 255
    pts = cv2.goodFeaturesToTrack(gray, maxCorners=max_corners, qualityLevel=0.01, minDistance=7, mask=mask)
    if pts is None or len(pts) < 6:
        pts = cv2.goodFeaturesToTrack(gray, maxCorners=max_corners, qualityLevel=0.01, minDistance=9)
    return pts


def track(video_path, *, anchor_norm=(0.5, 0.5), box_norm=None, trim_start=0.0, dur=None, out_json=None):
    """Track a Frame-0 normalized anchor (x, y) across all frames via Lucas-Kanade optical flow."""
    import cv2

    cap = cv2.VideoCapture(os.path.abspath(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"unable to open video for tracking: {video_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    if fps <= 0 or math.isnan(fps):
        fps = 30.0
    if trim_start > 0:
        cap.set(cv2.CAP_PROP_POS_MSEC, float(trim_start) * 1000.0)

    ok, frame0 = cap.read()
    if not ok or frame0 is None:
        cap.release()
        raise RuntimeError(f"failed reading frame 0 of {video_path}")

    H, W = frame0.shape[:2]
    ax, ay = float(anchor_norm[0]), float(anchor_norm[1])
    cx, cy = ax * W, ay * H
    cur_scale = 1.0
    prev_gray = cv2.cvtColor(frame0, cv2.COLOR_BGR2GRAY)
    p0 = _seed_features(prev_gray, cx, cy, W, H, box_norm=box_norm)
    lk_params = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03))

    max_frames = int(round(float(dur) * fps)) if dur and float(dur) > 0 else None
    records = [{
        "i": 0,
        "t": 0.0,
        "x": round(cx, 2),
        "y": round(cy, 2),
        "nx": round(cx / max(1, W), 5),
        "ny": round(cy / max(1, H), 5),
        "scale": 1.0,
    }]

    idx = 0
    while max_frames is None or (idx + 1) < max_frames:
        ok, frame = cap.read()
        if not ok or frame is None:
            break
        idx += 1
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if p0 is not None and len(p0) >= 3:
            p1, st1, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, p0, None, **lk_params)
            p0r, st2, _ = cv2.calcOpticalFlowPyrLK(gray, prev_gray, p1, None, **lk_params)
            fb_err = np.abs(p0 - p0r).reshape(-1, 2).max(axis=1)
            valid = (st1.reshape(-1) == 1) & (st2.reshape(-1) == 1) & (fb_err < 2.0)
            g0 = p0.reshape(-1, 2)[valid]
            g1 = p1.reshape(-1, 2)[valid]
            if len(g0) >= 3:
                deltas = g1 - g0
                dx = float(np.median(deltas[:, 0]))
                dy = float(np.median(deltas[:, 1]))
                cx = max(0.0, min(float(W), cx + dx))
                cy = max(0.0, min(float(H), cy + dy))
                if len(g0) >= 6:
                    c0 = np.median(g0, axis=0)
                    c1 = np.median(g1, axis=0)
                    r0 = np.median(np.linalg.norm(g0 - c0, axis=1))
                    r1 = np.median(np.linalg.norm(g1 - c1, axis=1))
                    if r0 > 4.0 and r1 > 4.0:
                        step_s = max(0.95, min(1.05, float(r1 / r0)))
                        cur_scale = max(0.4, min(2.5, cur_scale * step_s))
                p0 = g1.reshape(-1, 1, 2)
            else:
                p0 = None

        if p0 is None or len(p0) < 12:
            p0 = _seed_features(gray, cx, cy, W, H, box_norm=None)
        prev_gray = gray

        records.append({
            "i": idx,
            "t": round(idx / fps, 4),
            "x": round(cx, 2),
            "y": round(cy, 2),
            "nx": round(cx / max(1, W), 5),
            "ny": round(cy / max(1, H), 5),
            "scale": round(cur_scale, 4),
        })

    cap.release()
    result = {
        "video": os.path.abspath(video_path),
        "width": W,
        "height": H,
        "fps": round(fps, 3),
        "anchor_norm": [ax, ay],
        "frame_count": len(records),
        "frames": records,
    }
    if out_json:
        out_abs = os.path.abspath(out_json)
        os.makedirs(os.path.dirname(out_abs), exist_ok=True)
        with open(out_abs, "w", encoding="utf-8") as fp:
            json.dump(result, fp, indent=2)
            fp.write("\n")
    return result


def _make_contact_shadow(w, h):
    sw, sh = max(16, int(round(w * 0.78))), max(8, int(round(max(10, h * 0.14))))
    sh_img = Image.new("RGBA", (sw + 32, sh + 24), (0, 0, 0, 0))
    ImageDraw.Draw(sh_img).ellipse([16, 12, 16 + sw, 12 + sh], fill=(10, 12, 16, 115))
    sh_img = sh_img.filter(ImageFilter.GaussianBlur(max(3, sh // 4)))
    return np.array(sh_img)


def _alpha_composite_roi(dst_bgr, rgba_arr, x0, y0):
    H, W = dst_bgr.shape[:2]
    oh, ow = rgba_arr.shape[:2]
    x_s, y_s = max(0, x0), max(0, y0)
    x_e, y_e = min(W, x0 + ow), min(H, y0 + oh)
    if x_e <= x_s or y_e <= y_s:
        return
    sx0, sy0 = x_s - x0, y_s - y0
    sx1, sy1 = sx0 + (x_e - x_s), sy0 + (y_e - y_s)
    patch = rgba_arr[sy0:sy1, sx0:sx1]
    alpha = patch[:, :, 3:4].astype(np.float32) / 255.0
    rgb = patch[:, :, :3][:, :, ::-1].astype(np.float32)  # RGB -> BGR
    roi = dst_bgr[y_s:y_e, x_s:x_e].astype(np.float32)
    dst_bgr[y_s:y_e, x_s:x_e] = np.clip(rgb * alpha + roi * (1.0 - alpha), 0, 255).astype(np.uint8)


def overlay_tracked(
    footage_mp4,
    overlay_png,
    track_data,
    out_mp4,
    *,
    trim_start=0.0,
    dur=None,
    scale=0.36,
    anchor="bottom-center",
    shadow=True,
    keep_audio=False,
):
    """Composite a transparent PNG character/object onto moving footage locked to track_data."""
    import cv2

    with Image.open(os.path.abspath(overlay_png)) as im:
        src_rgba = im.convert("RGBA")

    cap = cv2.VideoCapture(os.path.abspath(footage_mp4))
    if not cap.isOpened():
        raise RuntimeError(f"unable to open footage: {footage_mp4}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or track_data.get("fps") or 30.0)
    if fps <= 0 or math.isnan(fps):
        fps = 30.0
    if trim_start > 0:
        cap.set(cv2.CAP_PROP_POS_MSEC, float(trim_start) * 1000.0)

    ok, frame0 = cap.read()
    if not ok or frame0 is None:
        cap.release()
        raise RuntimeError(f"failed reading frame 0 of {footage_mp4}")

    H, W = frame0.shape[:2]
    frames_meta = track_data.get("frames") or [{"nx": 0.5, "ny": 0.5, "scale": 1.0}]
    max_frames = int(round(float(dur) * fps)) if dur and float(dur) > 0 else None

    out_abs = os.path.abspath(out_mp4)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    ff = find_ffmpeg()

    cmd = [
        ff, "-hide_banner", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps:.4f}", "-i", "-",
    ]
    if keep_audio:
        if trim_start > 0:
            cmd += ["-ss", f"{float(trim_start):.3f}"]
        if dur and float(dur) > 0:
            cmd += ["-t", f"{float(dur):.3f}"]
        cmd += ["-i", os.path.abspath(footage_mp4), "-map", "0:v", "-map", "1:a?", "-shortest"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_abs]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    shadow_cache = {}
    scaled_cache = {}

    def _draw_one(frame, idx):
        m = frames_meta[min(idx, len(frames_meta) - 1)]
        px = int(round(float(m.get("nx", 0.5)) * W))
        py = int(round(float(m.get("ny", 0.5)) * H))
        rel_s = float(m.get("scale", 1.0))
        target_h = max(24, int(round(H * float(scale) * rel_s)))
        target_h_q = (target_h // 2) * 2
        if target_h_q not in scaled_cache:
            tw = max(24, int(round(src_rgba.width * (target_h_q / max(1, src_rgba.height)))))
            scaled_cache[target_h_q] = np.array(src_rgba.resize((tw, target_h_q), Image.Resampling.LANCZOS))
            if shadow:
                shadow_cache[target_h_q] = _make_contact_shadow(tw, target_h_q)

        ov = scaled_cache[target_h_q]
        oh, ow = ov.shape[:2]
        if anchor == "bottom-center":
            x0, y0 = px - ow // 2, py - oh
            if shadow:
                sh = shadow_cache[target_h_q]
                _alpha_composite_roi(frame, sh, px - sh.shape[1] // 2, py - sh.shape[0] // 2)
        else:
            x0, y0 = px - ow // 2, py - oh // 2
            if shadow:
                sh = shadow_cache[target_h_q]
                _alpha_composite_roi(frame, sh, px - sh.shape[1] // 2, py + oh // 2 - sh.shape[0] // 2)

        _alpha_composite_roi(frame, ov, x0, y0)

    count = 0
    try:
        _draw_one(frame0, 0)
        proc.stdin.write(frame0.tobytes())
        count = 1
        while max_frames is None or count < max_frames:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            _draw_one(frame, count)
            proc.stdin.write(frame.tobytes())
            count += 1
    finally:
        cap.release()
        if proc.stdin:
            proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        if proc.stderr:
            proc.stderr.close()
        rc = proc.wait(timeout=120)
        if rc != 0:
            raise RuntimeError(f"ffmpeg mux failed ({rc}):\n{stderr[-800:]}")

    return {"out_mp4": out_abs, "frames": count, "width": W, "height": H, "fps": round(fps, 3)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    pt = sub.add_parser("track", help="track normalized anchor x,y across footage into track.json")
    pt.add_argument("video")
    pt.add_argument("--at", default="0.5,0.5", help="Frame-0 anchor norm x,y (e.g. 0.65,0.75)")
    pt.add_argument("--trim-start", type=float, default=0.0)
    pt.add_argument("--dur", type=float, default=0.0)
    pt.add_argument("--out", default="track.json")

    pp = sub.add_parser("place", help="place RGBA overlay onto footage locked to track.json")
    pp.add_argument("video")
    pp.add_argument("overlay")
    pp.add_argument("--track", default="", help="existing track.json (else auto-tracks --at)")
    pp.add_argument("--at", default="0.5,0.5")
    pp.add_argument("--scale", type=float, default=0.36, help="overlay height relative to video height")
    pp.add_argument("--anchor", default="bottom-center", choices=("bottom-center", "center"))
    pp.add_argument("--no-shadow", action="store_true")
    pp.add_argument("--keep-audio", action="store_true")
    pp.add_argument("--out", default="tracked_out.mp4")

    pc = sub.add_parser("cutout", help="extract transparent RGBA cutout PNG via rembg")
    pc.add_argument("src")
    pc.add_argument("out")
    pc.add_argument("--model", default="u2net")

    a = ap.parse_args(argv)
    if a.cmd == "cutout":
        out = cutout(a.src, a.out, model=a.model)
        print(f"cutout RGBA -> {out}")
        return

    ax, ay = [float(v.strip()) for v in a.at.split(",")[:2]]
    if a.cmd == "track":
        res = track(a.video, anchor_norm=(ax, ay), trim_start=a.trim_start, dur=a.dur or None, out_json=a.out)
        print(f"tracked {res['frame_count']} frames -> {os.path.abspath(a.out)}")
        return

    if a.track and os.path.isfile(a.track):
        with open(a.track, encoding="utf-8-sig") as fp:
            tdata = json.load(fp)
    else:
        tdata = track(a.video, anchor_norm=(ax, ay))
    res = overlay_tracked(
        a.video, a.overlay, tdata, a.out,
        scale=a.scale, anchor=a.anchor, shadow=not a.no_shadow, keep_audio=a.keep_audio,
    )
    print(f"placed tracked overlay ({res['frames']} frames) -> {res['out_mp4']}")


if __name__ == "__main__":
    main()
