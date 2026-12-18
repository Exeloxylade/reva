"""Local measurements and time-coded inspection of actual videos. No network calls."""
import json
import math
from pathlib import Path
import subprocess
import tempfile

from scripts import vault
from scripts._common import find_ffmpeg, find_ffprobe


def audio(path, duration):
    import numpy as np
    result = subprocess.run([find_ffprobe(), "-v", "error", "-show_streams", "-of", "json", str(path)],
                            capture_output=True, check=True)
    track = next((s for s in json.loads(result.stdout)["streams"] if s["codec_type"] == "audio"), None)
    if not track:
        return {"present": False}
    # Process short blocks so long videos do not need a second copy of the sound in memory.
    peaks, levels = [], []
    with subprocess.Popen([find_ffmpeg(), "-v", "error", "-i", str(path), "-map", "0:a:0",
                           "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], stdout=subprocess.PIPE) as proc:
        while block := proc.stdout.read(16000):
            samples = np.frombuffer(block, dtype="<f4")
            peaks.append(float(np.abs(samples).max()))
            levels.append(round(10 * math.log10(max(float(np.mean(samples**2)), 1e-10)), 1))
        if proc.wait():
            raise ValueError("Audio decoding failed")
    return {"present": True, "peak": round(max(peaks, default=0), 4),
            "delta_s": round(float(track.get("duration", len(levels) / 4)) - duration, 3),
            "quarter_second_dbfs": levels}


def analyze(path, output, hz=4):
    import cv2
    import numpy as np
    path, output = Path(path).resolve(), Path(output).resolve()
    if not 1 <= hz <= 24 or not path.is_file() or output.exists():
        raise ValueError("Supply a video, 1-24 samples/sec and a new report folder")
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or not math.isfinite(fps) or fps < 1:
        cap.release()
        raise ValueError("No decodable video stream")
    width, height = (int(cap.get(k)) for k in (3, 4))
    size = tuple(max(2, round(d * 240 / max(width, height))) for d in (width, height))
    step = max(1, round(fps / hz))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    interval = max(1, math.ceil(total / step / 12))
    samples, frames, warnings, cuts, colors = [], [], [], [], []
    prior = None
    index = still = 0
    last = {}
    def flag(name, at):
        if at - last.get(name, -10) > 2:
            warnings.append({"at": round(at, 3), "check": name})
        last[name] = at

    try:
        while cap.grab():
            n = index
            index += 1
            if n % step:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                raise ValueError(f"Frame {n} unreadable")
            at = round(n / fps, 3)
            thumb = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)
            gray = cv2.cvtColor(thumb, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 60, 155)
            density = round(float((edges > 0).mean()), 4)
            moments = cv2.moments(edges)
            center = [round(moments["m10"] / moments["m00"] / size[0], 3),
                      round(moments["m01"] / moments["m00"] / size[1], 3)] if moments["m00"] else None
            contrast = round(float(gray.std()), 2)
            if contrast < 3:
                flag("near-uniform frame", at)
            elif contrast < 13:
                flag("low contrast", at)
            border = np.concatenate((edges[1], edges[-2], edges[:, 1], edges[:, -2]))
            if (border > 0).mean() > .12:
                flag("detail near edge, check crop", at)
            delta, drift = 0., [0., 0.]
            if prior is not None:
                diff = cv2.absdiff(prior, gray)
                delta = round(float(diff.mean()), 2)
                if (diff > 35).mean() > .45:
                    cuts.append(at)
                elif delta > 1:
                    flow = cv2.calcOpticalFlowFarneback(prior, gray, None, .5, 2, 13, 2, 5, 1.1, 0)
                    drift = [round(float(v), 2) for v in np.median(flow.reshape(-1, 2), axis=0)]
                still = still + 1 if delta < .35 else 0
                if still * step / fps >= 2:
                    flag("static for two seconds", at)
            prior = gray
            if len(samples) % interval == 0 and len(frames) < 12:
                colors.append(thumb[::3, ::3].reshape(-1, 3))
                cv2.rectangle(thumb, (0, 0), (78, 19), (24, 24, 26), -1)
                cv2.putText(thumb, f"{at:.2f}s", (4, 14), 0, .39, (220, 255, 238), 1, cv2.LINE_AA)
                frames.append(thumb)
            samples.append(dict(at=at, contrast=contrast, edge_density=density, focus_xy=center,
                                motion=delta, flow_xy=drift))
    finally:
        cap.release()
    if not samples or (total and index < total - 1):
        raise ValueError("Empty or incomplete decode")
    duration = index / fps
    sound = audio(path, duration)
    if not sound["present"]:
        flag("no audio stream", 0)
    else:
        if abs(sound["delta_s"]) > max(.1, 2 / fps):
            flag("audio/video length mismatch", min(duration, duration + sound["delta_s"]))
        if sound["peak"] < .001:
            flag("silent mix", 0)
    # Five most common quantized colors, with actual mean RGB in each bin.
    rgb = np.vstack(colors)[:, ::-1].astype(np.int32)
    keys = (rgb // 32) @ [64, 8, 1]
    bins = np.bincount(keys)
    palette = ["#%02x%02x%02x" % tuple(rgb[keys == k].mean(axis=0).astype(int))
               for k in bins.argsort()[::-1][:5] if bins[k]]
    data = dict(schema="reva-blueprint/1", source=path.name, sha256=vault.digest(path),
                size=[width, height], fps=fps, frames=index, duration=round(duration, 4),
                sampling_hz=round(fps / step, 3), palette=palette, possible_cuts=cuts,
                typical_shot_s=round(duration / (len(cuts)+1), 2), audio=sound, warnings=warnings,
                samples=samples)
    cols = 4 if width < height else 3
    while len(frames) % cols:
        frames.append(np.zeros_like(frames[0]))
    sheet = np.vstack([np.hstack(frames[i:i+cols]) for i in range(0, len(frames), cols)])
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp) / "result"
        folder.mkdir()
        (folder / "frames.jpg").write_bytes(cv2.imencode(".jpg", sheet)[1].tobytes())
        (folder / "blueprint.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        folder.rename(output)
    return data


def compare(before, after):
    """Compare decoded frames at the same timeline positions without resizing or seeking."""
    import cv2
    left, right = (cv2.VideoCapture(str(path)) for path in (before, after))
    worst, changed, frames, total = [], 0, 0, 0.
    try:
        fps = left.get(cv2.CAP_PROP_FPS)
        if not fps or not math.isclose(fps, right.get(cv2.CAP_PROP_FPS), abs_tol=.001):
            raise ValueError("Need readable clips with the same frame rate")
        while True:
            ok_a, a = left.read()
            ok_b, b = right.read()
            if not ok_a and not ok_b:
                break
            if not ok_a or not ok_b or a.shape != b.shape:
                raise ValueError(f"Frame count or dimensions differ at frame {frames}")
            delta = float(cv2.absdiff(a, b).mean())
            total += delta
            if delta:
                changed += 1
                worst.append((delta, frames))
                worst = sorted(worst, reverse=True)[:10]
            frames += 1
        if not frames or any(frames < int(v.get(cv2.CAP_PROP_FRAME_COUNT)) for v in (left, right)):
            raise ValueError("Incomplete video decode")
    finally:
        left.release()
        right.release()
    def audio_digest(path):
        probe = subprocess.run([find_ffprobe(), "-v", "error", "-select_streams", "a:0",
                                "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
                               check=True, capture_output=True)
        if not probe.stdout.strip():
            return None
        return subprocess.check_output([find_ffmpeg(), "-v", "error", "-i", str(path), "-map", "0:a:0",
                                        "-c:a", "pcm_f32le", "-f", "hash", "-hash", "sha256", "-"],
                                       text=True).strip()
    track_a, track_b = audio_digest(before), audio_digest(after)
    return {"schema":"reva-compare/1", "reference":vault.digest(Path(before)), "candidate":vault.digest(Path(after)),
            "frames":frames, "fps":fps, "changed_frames":changed, "mean_abs_channel_delta":total / frames,
            "audio_match":track_a == track_b if track_a or track_b else None,
            "largest_differences":[{"frame":i, "seconds":i / fps, "mean_abs_channel_delta":v} for v,i in worst]}
