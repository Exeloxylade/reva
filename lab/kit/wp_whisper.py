#!/usr/bin/env python3
"""
wp_whisper.py — Local Whisper.cpp Word-Level Aligner for Weird Protocol / SCEE.

Uses the locally installed whisper-cli.exe + ggml-small.bin to extract exact
millisecond word-level timestamps from a single continuous 1-shot Master VO WAV,
and optionally performs ground-truth script-to-Whisper forced alignment (`--script`)
so domain terms (WKSI, 12b-25, NT 10-Q, etc.) and clipped initials keep exact
display spelling with monotonic timestamps.

Usage:
  python lab/kit/wp_whisper.py projects/<slug>/audio/master_vo.wav --out projects/<slug>/audio/master_words.json
  python lab/kit/wp_whisper.py projects/<slug>/audio/master_vo.wav --script projects/<slug>/audio/script.txt --out projects/<slug>/audio/master_words.json
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

DEFAULT_CLI = r"C:\Users\Ahmad\OneDrive\Documents\A AGENTIC AI WORKS\Agentic AI\Automated Lunch Free\resources\whisper\whisper-cli.exe"
DEFAULT_MODEL = r"C:\Users\Ahmad\AppData\Roaming\Bang Story\models\whisper\ggml-small.bin"


def wav_dur(p):
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def parse_whisper_json(jpath):
    data = json.load(open(jpath, encoding="utf-8", errors="replace"))
    words = []
    segments = []
    for seg in data.get("transcription", []):
        st = seg.get("offsets", {}).get("from", 0) / 1000.0
        en = seg.get("offsets", {}).get("to", 0) / 1000.0
        txt = (seg.get("text") or "").strip()
        if txt:
            segments.append({"start": round(st, 3), "end": round(en, 3), "text": txt})
        cur_w = ""
        w_start = None
        w_end = None
        for tok in seg.get("tokens", []):
            t_str = tok.get("text", "")
            if t_str.startswith("[_") and t_str.endswith("]"):
                continue
            off = tok.get("offsets", {})
            ts = off.get("from", 0) / 1000.0
            te = off.get("to", 0) / 1000.0
            if t_str.startswith(" ") and cur_w.strip():
                words.append({"word": cur_w.strip(), "start": round(w_start, 3), "end": round(w_end, 3)})
                cur_w = t_str
                w_start = ts
                w_end = te
            else:
                if w_start is None:
                    w_start = ts
                cur_w += t_str
                w_end = te
        if cur_w.strip() and w_start is not None:
            words.append({"word": cur_w.strip(), "start": round(w_start, 3), "end": round(w_end, 3)})
    return words, segments


def load_script_text(path):
    raw = open(path, encoding="utf-8-sig").read().strip()
    if path.lower().endswith(".json"):
        obj = json.loads(raw)
        if isinstance(obj, dict):
            if isinstance(obj.get("turns"), list):
                parts = [str(t.get("text", "")).strip() for t in obj["turns"] if isinstance(t, dict) and t.get("text")]
                return " ".join(parts)
            if "text" in obj:
                return str(obj["text"]).strip()
            raise ValueError(f"Unsupported script JSON schema in {path} (expected 'turns' or 'text')")
        if isinstance(obj, list):
            parts = [str(t.get("text", "") if isinstance(t, dict) else t).strip() for t in obj]
            return " ".join(p for p in parts if p)
    return raw


def merge_whisper_tokens(words):
    """Merge standalone punctuation, contractions ('s/'t/etc.), and '-' tokens into the preceding Whisper word."""
    merged = []
    contractions = {"'s", "'t", "'re", "'ve", "'ll", "'d", "'m", "n't"}
    for w in words:
        tok = (w.get("word") or "").strip()
        if not tok:
            continue
        low = tok.lower()
        is_punct_only = bool(re.fullmatch(r"[^\w]+", tok))
        should_merge = bool(merged) and (is_punct_only or low in contractions or tok == "-")
        if should_merge:
            merged[-1]["word"] = merged[-1]["word"] + tok
            merged[-1]["end"] = max(merged[-1]["end"], float(w["end"]))
        else:
            merged.append({
                "word": tok,
                "start": float(w["start"]),
                "end": float(w["end"]),
            })
    return merged


def _norm_alnum(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def align_script_to_whisper(script_text, raw_words, dur):
    """Align ground-truth script words to Whisper word timestamps using char-level SequenceMatcher."""
    script_tokens = script_text.split()
    if not script_tokens:
        return [], 0.0

    w_merged = merge_whisper_tokens(raw_words)

    # Build concatenated lowercase-alphanumeric strings and char -> word-index maps
    s_chars = []
    s_map = []
    s_norms = []
    for idx, tok in enumerate(script_tokens):
        n = _norm_alnum(tok)
        s_norms.append(n)
        if n:
            s_chars.append(n)
            s_map.extend([idx] * len(n))
    s_str = "".join(s_chars)

    w_chars = []
    w_map = []
    for idx, w in enumerate(w_merged):
        n = _norm_alnum(w["word"])
        if n:
            w_chars.append(n)
            w_map.extend([idx] * len(n))
    w_str = "".join(w_chars)

    matched_w_indices = [set() for _ in script_tokens]
    if s_str and w_str:
        sm = difflib.SequenceMatcher(None, s_str, w_str, autojunk=False)
        for blk in sm.get_matching_blocks():
            if blk.size <= 0:
                continue
            for k in range(blk.size):
                si = s_map[blk.a + k]
                wi = w_map[blk.b + k]
                matched_w_indices[si].add(wi)

    aligned = []
    matched_count = 0
    for idx, tok in enumerate(script_tokens):
        wis = matched_w_indices[idx]
        if wis:
            st = min(w_merged[i]["start"] for i in wis)
            en = max(w_merged[i]["end"] for i in wis)
            aligned.append({"word": tok, "start": st, "end": en, "src": "match", "_wis": sorted(wis)})
            matched_count += 1
        else:
            aligned.append({"word": tok, "start": None, "end": None, "src": "interp", "_wis": []})

    # Split runs of consecutive matched words that share the exact same single Whisper token
    i = 0
    n_tok = len(aligned)
    while i < n_tok:
        if aligned[i]["src"] == "match" and len(aligned[i]["_wis"]) == 1:
            j = i + 1
            while j < n_tok and aligned[j]["src"] == "match" and aligned[j]["_wis"] == aligned[i]["_wis"]:
                j += 1
            if j - i > 1:
                span_s = aligned[i]["start"]
                span_e = aligned[i]["end"]
                weights = [max(1, len(s_norms[k]) or len(aligned[k]["word"])) for k in range(i, j)]
                tot_w = float(sum(weights))
                cur = span_s
                for k, wt in zip(range(i, j), weights):
                    nxt = cur + (span_e - span_s) * (wt / tot_w)
                    aligned[k]["start"] = cur
                    aligned[k]["end"] = nxt
                    cur = nxt
            i = j
        else:
            i += 1

    # Proportionally interpolate unmatched runs by character length between matched neighbors
    i = 0
    while i < n_tok:
        if aligned[i]["src"] == "interp":
            j = i
            while j < n_tok and aligned[j]["src"] == "interp":
                j += 1
            left_t = aligned[i - 1]["end"] if i > 0 and aligned[i - 1]["end"] is not None else 0.0
            right_t = aligned[j]["start"] if j < n_tok and aligned[j]["start"] is not None else dur
            if right_t < left_t:
                right_t = left_t
            weights = [max(1, len(s_norms[k]) or len(aligned[k]["word"])) for k in range(i, j)]
            tot_w = float(sum(weights))
            cur = left_t
            for k, wt in zip(range(i, j), weights):
                nxt = cur + (right_t - left_t) * (wt / tot_w)
                aligned[k]["start"] = cur
                aligned[k]["end"] = nxt
                cur = nxt
            i = j
        else:
            i += 1

    # Enforce strict monotonic non-decreasing timestamps: 0 <= start <= end <= dur, prev.end <= cur.start
    for idx, item in enumerate(aligned):
        st = max(0.0, min(dur, float(item["start"])))
        en = max(st, min(dur, float(item["end"])))
        item["start"] = st
        item["end"] = en
        if idx > 0:
            prev = aligned[idx - 1]
            if item["start"] < prev["end"]:
                if item["start"] >= prev["start"]:
                    prev["end"] = item["start"]
                else:
                    item["start"] = prev["end"]
                    if item["end"] < item["start"]:
                        item["end"] = item["start"]

    # Round to milliseconds and verify monotonicity post-rounding
    out_words = []
    for idx, item in enumerate(aligned):
        st = round(item["start"], 3)
        en = round(item["end"], 3)
        if idx > 0 and st < out_words[idx - 1]["end"]:
            if st >= out_words[idx - 1]["start"]:
                out_words[idx - 1]["end"] = st
            else:
                st = out_words[idx - 1]["end"]
        if en < st:
            en = st
        out_words.append({
            "word": item["word"],
            "start": st,
            "end": en,
            "src": item["src"],
        })

    match_ratio = round(matched_count / float(len(script_tokens)), 4)
    return out_words, match_ratio


def main():
    ap = argparse.ArgumentParser(description="Word-level Whisper alignment for continuous Weird Protocol Master VO")
    ap.add_argument("wav", help="Path to master VO WAV")
    ap.add_argument("--out", required=True, help="Output JSON path for words & segments")
    ap.add_argument("--script", default=None, help="Optional ground-truth script (.txt or .json) for forced alignment")
    ap.add_argument("--lang", default="en", help="Language code (default: en)")
    ap.add_argument("--cli", default=DEFAULT_CLI)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    args = ap.parse_args()

    if not os.path.exists(args.cli):
        sys.exit(f"ERROR: whisper-cli.exe not found at {args.cli}")
    if not os.path.exists(args.model):
        sys.exit(f"ERROR: ggml-small.bin not found at {args.model}")
    if args.script and not os.path.exists(args.script):
        sys.exit(f"ERROR: script file not found at {args.script}")

    dur = wav_dur(args.wav)
    with tempfile.TemporaryDirectory() as td:
        wav16 = os.path.join(td, "vo16k.wav")
        out_base = os.path.join(td, "whisper_out")
        subprocess.run(
            ["ffmpeg", "-y", "-i", args.wav, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", wav16],
            check=True, capture_output=True
        )
        cmd = [
            args.cli, "-m", args.model, "-f", wav16,
            "-l", args.lang, "-ojf", "-ml", "1", "-of", out_base,
            "-t", str(max(4, min(8, os.cpu_count() or 4)))
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        jpath = out_base + ".json"
        if r.returncode != 0 or not os.path.exists(jpath):
            sys.exit(f"ERROR: whisper-cli failed (rc={r.returncode}):\n{r.stderr[-800:]}")
        raw_words, segments = parse_whisper_json(jpath)

    if args.script:
        script_text = load_script_text(args.script)
        words, match_ratio = align_script_to_whisper(script_text, raw_words, dur)
        if match_ratio < 0.85:
            print(f"WARNING: Low script-to-Whisper match_ratio ({match_ratio:.3f} < 0.85) — check script vs VO audio!", file=sys.stderr)
        result = {
            "source_wav": os.path.abspath(args.wav),
            "source_script": os.path.abspath(args.script),
            "dur": round(dur, 3),
            "word_count": len(words),
            "segment_count": len(segments),
            "aligned_to_script": True,
            "match_ratio": match_ratio,
            "words": words,
            "raw_words": raw_words,
            "segments": segments,
        }
    else:
        words = raw_words
        result = {
            "source_wav": os.path.abspath(args.wav),
            "dur": round(dur, 3),
            "word_count": len(words),
            "segment_count": len(segments),
            "words": words,
            "segments": segments,
        }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    extra = f" | aligned_to_script=True | match_ratio={result['match_ratio']:.4f}" if args.script else ""
    print(f"WHISPER_ALIGN_OK -> {args.out} | dur={dur:.3f}s | words={len(words)} | segments={len(segments)}{extra}")


if __name__ == "__main__":
    main()
