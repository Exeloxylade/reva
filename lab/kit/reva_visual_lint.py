#!/usr/bin/env python3
"""
reva_visual_lint.py — Gate 3 Visual Anti-Slop, HTML-Dashboard Clutter, 360px Mobile Legibility,
Alive-Motion Ratio, Style-Cohesion & Cross-Episode dHash Engine.

Two modes:
  1. Live CDP Hook (called automatically inside `reva_render.py qc` with DOM + pixel frames).
  2. Offline Sheet/Project Audit:
       python lab/kit/reva_visual_lint.py projects/<slug> [--sheet qc/qc_sheet.jpg] [--out qc/visual_lint.json]
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

KIT_DIR = Path(__file__).resolve().parent
RULES_PATH = KIT_DIR / "anti_slop_rules.json"

if str(KIT_DIR) not in sys.path:
    sys.path.insert(0, str(KIT_DIR))
import channel_memory  # noqa: E402


DOM_INSPECT_JS = r"""
() => {
  const vw = window.innerWidth || 1920;
  const vh = window.innerHeight || 1080;
  const scale = vw / 1920;
  let visibleWords = 0;
  let cardBoxes = 0;
  let pillBadges = 0;
  let tinyTextNodes = 0;
  let checkmarkItems = 0;
  let isEvidenceDoc = false;
  let hasCanvas = false;
  let hasSvg = false;

  const canvases = document.querySelectorAll('canvas');
  for (const c of canvases) {
    const r = c.getBoundingClientRect();
    if (r.width >= vw * 0.4 && r.height >= vh * 0.4) hasCanvas = true;
  }
  const svgs = document.querySelectorAll('svg');
  for (const s of svgs) {
    const r = s.getBoundingClientRect();
    if (r.width >= vw * 0.4 && r.height >= vh * 0.4) hasSvg = true;
  }

  // Check explicit evidence-doc marker or SEC/FRED filing text
  if (document.querySelector('[data-role="evidence-doc"], .evidence-doc, .filing-doc')) {
    isEvidenceDoc = true;
  }

  // Gather visible DOM text & UI box signatures
  const els = document.querySelectorAll('div, section, article, span, p, h1, h2, h3, h4, li, td, th, label, text');
  const seenText = new Set();
  for (const el of els) {
    const cs = window.getComputedStyle(el);
    if (!cs || cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') < 0.08) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4 || r.right < 0 || r.bottom < 0 || r.left > vw || r.top > vh) continue;

    // UI Card / Pill detection on non-SVG HTML boxes
    if (el.tagName !== 'text' && el.tagName !== 'tspan') {
      const bw = parseFloat(cs.borderTopWidth || '0') + parseFloat(cs.borderLeftWidth || '0');
      const br = parseFloat(cs.borderTopLeftRadius || '0');
      const bg = cs.backgroundColor || '';
      const hasBg = bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent';
      if (bw >= 1 && br >= 6 && r.width >= 140 && r.height >= 60 && r.width < vw * 0.85 && r.height < vh * 0.85) {
        cardBoxes++;
      }
      if (hasBg && br >= 14 && r.height >= 16 && r.height <= 48 && r.width >= 40 && r.width <= 380) {
        pillBadges++;
      }
    }

    // Leaf text count
    if (el.children.length === 0 || el.tagName === 'text') {
      const txt = (el.textContent || '').trim();
      if (!txt || seenText.has(txt + '@' + Math.round(r.left) + ',' + Math.round(r.top))) continue;
      seenText.add(txt + '@' + Math.round(r.left) + ',' + Math.round(r.top));
      const words = txt.split(/\s+/).filter(Boolean);
      visibleWords += words.length;
      if (/[✓✔☑]/.test(txt)) checkmarkItems++;
      if (/FORM\s+(?:NT\s+)?10-[QK]|12b-25|FEDERAL RESERVE|SECURITIES AND EXCHANGE/i.test(txt)) {
        isEvidenceDoc = true;
      }
      const fs = parseFloat(cs.fontSize || '24');
      if (words.length >= 2 && fs < 17 * Math.max(0.5, scale)) {
        tinyTextNodes++;
      }
    }
  }

  // Fallback to window.TEXTS(t) if canvas-driven
  if (typeof window.TEXTS === 'function' && visibleWords < 5) {
    try {
      const items = window.TEXTS(window._revaLastT || 0) || [];
      for (const it of items) {
        if (!it || !it.text) continue;
        visibleWords += String(it.text).trim().split(/\s+/).filter(Boolean).length;
      }
    } catch (_) {}
  }

  return {
    visible_words: visibleWords,
    card_boxes: cardBoxes,
    pill_badges: pillBadges,
    tiny_text_nodes: tinyTextNodes,
    checkmark_items: checkmarkItems,
    is_evidence_doc: isEvidenceDoc,
    renderer_hint: hasCanvas ? 'canvas' : (hasSvg ? 'svg' : 'dom')
  };
}
"""


def load_rules() -> dict:
    if RULES_PATH.is_file():
        return json.loads(RULES_PATH.read_text(encoding="utf-8"))
    return {
        "visual": {
            "non_filing_words_warn": 36,
            "non_filing_words_fail": 56,
            "max_card_boxes_warn": 4,
            "max_card_boxes_fail": 6,
            "max_pill_badges_warn": 4,
            "max_pill_badges_fail": 7,
            "min_readable_font_px_1080": 17,
            "min_alive_motion_ratio": 0.60,
            "alive_frame_diff_threshold": 0.45,
            "max_style_jump_ratio": 0.55,
            "mobile_preview_width": 360,
        }
    }


def _frame_pixel_metrics(im: Image.Image) -> dict:
    """Measure pixel-level clutter, busy-edge ratio, background brightness, and 360px mobile readability."""
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]

    # Sample border pixels to classify background world (whiteboard vs dark obsidian vs warm storybook vs teal desk)
    h, w = gray.shape
    border = np.concatenate([
        rgb[0:max(2, h // 20), :, :].reshape(-1, 3),
        rgb[h - max(2, h // 20):h, :, :].reshape(-1, 3),
        rgb[:, 0:max(2, w // 20), :].reshape(-1, 3),
        rgb[:, w - max(2, w // 20):w, :].reshape(-1, 3),
    ], axis=0)
    bg_rgb = border.mean(axis=0)
    bg_luma = float(0.299 * bg_rgb[0] + 0.587 * bg_rgb[1] + 0.114 * bg_rgb[2])

    if bg_luma >= 228 and (bg_rgb.max() - bg_rgb.min()) < 18:
        world = "whiteboard"
    elif bg_luma <= 48:
        world = "dark_obsidian"
    elif bg_rgb[1] > bg_rgb[0] + 10 and bg_rgb[1] > bg_rgb[2] + 4 and bg_luma < 150:
        world = "teal_desk"
    elif bg_rgb[0] > bg_rgb[2] + 12 and bg_luma > 80:
        world = "warm_storybook"
    else:
        world = "editorial_mid"

    # Downscaled 360px mobile simulation + edge clutter density
    mob_w = 360
    mob_h = max(120, round(mob_w * h / max(1, w)))
    mob_gray = np.asarray(im.convert("L").resize((mob_w, mob_h), Image.Resampling.LANCZOS), dtype=np.float32)
    gx = np.abs(np.diff(mob_gray, axis=1))
    gy = np.abs(np.diff(mob_gray, axis=0))
    edge_mag = (gx[:-1, :] + gy[:, :-1]) * 0.5
    high_edge_ratio = float((edge_mag > 18.0).mean())

    # Detect sharp horizontal + vertical axis-aligned UI grid lines (dashboard / multi-box fingerprint)
    horiz_strong = float((gy > 22.0).mean(axis=1).max()) if gy.size else 0.0
    vert_strong = float((gx > 22.0).mean(axis=0).max()) if gx.size else 0.0
    # Count distinct long straight grid/box runs
    h_box_lines = int(((gy > 20.0).mean(axis=1) > 0.35).sum())
    v_box_lines = int(((gx > 20.0).mean(axis=0) > 0.35).sum())
    grid_box_index = min(20, (h_box_lines + v_box_lines) // 2)

    # Measure flat digital surface ratio (HTML/UI cards have >= 42% near-zero-gradient solid fills;
    # painterly illustrated rooms have rich textures and much lower flat ratio)
    gx_full = np.abs(np.diff(gray, axis=1))
    gy_full = np.abs(np.diff(gray, axis=0))
    grad_full = (gx_full[:-1, :] + gy_full[:, :-1]) * 0.5
    flat_surface_ratio = float((grad_full < 2.2).mean())

    # Mobile micro-detail soup ratio: high edge energy + lots of tiny high-frequency pockets
    busy_cells = 0
    ch, cw = max(1, edge_mag.shape[0] // 6), max(1, edge_mag.shape[1] // 6)
    for r in range(6):
        for c in range(6):
            cell = edge_mag[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            if cell.size and float((cell > 18.0).mean()) > 0.17:
                busy_cells += 1

    return {
        "world": world,
        "bg_luma": round(bg_luma, 1),
        "flat_surface_ratio": round(flat_surface_ratio, 3),
        "mobile_edge_ratio": round(high_edge_ratio, 3),
        "mobile_busy_cells_36": busy_cells,
        "grid_box_index": grid_box_index,
        "horiz_max": round(horiz_strong, 2),
        "vert_max": round(vert_strong, 2),
        "dhash": channel_memory.compute_dhash(im),
    }


def save_mobile_sheet(pil_frames: list[tuple[float, Image.Image]], labels: list[str], out_path: Path, cols: int = 3) -> str | None:
    if not pil_frames:
        return None
    tw = 360
    sample_w, sample_h = pil_frames[0][1].size
    th = max(120, round(tw * sample_h / max(1, sample_w)))
    rows = math.ceil(len(pil_frames) / cols)
    hdr_h = 26
    sheet = Image.new("RGB", (cols * tw, rows * (th + hdr_h)), (14, 16, 22))
    draw = ImageDraw.Draw(sheet)
    for idx, (ts, im) in enumerate(pil_frames):
        tile = im.resize((tw, th), Image.Resampling.LANCZOS)
        x = (idx % cols) * tw
        y = (idx // cols) * (th + hdr_h)
        sheet.paste(tile, (x, y + hdr_h))
        lbl = labels[idx] if idx < len(labels) else f"t={ts:.1f}s"
        bar_col = (120, 32, 32) if "CLUTTER" in lbl or "DASH" in lbl else (26, 32, 44)
        draw.rectangle([x, y, x + tw, y + hdr_h], fill=bar_col)
        draw.text((x + 8, y + 6), f"360px | {lbl[:42]}", fill=(248, 250, 252))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=88)
    return str(out_path)


def evaluate_frames(
    pil_frames: list[tuple[float, Image.Image]],
    dom_stats: list[dict] | None = None,
    alive_deltas: list[float] | None = None,
    slug: str = "scene",
    out_dir: Path | None = None,
    check_memory: bool = True,
) -> dict:
    vr = load_rules()["visual"]
    beats = []
    worlds = []
    dhashes = []
    clutter_fails = 0
    clutter_warns = 0
    dashboard_frames = 0
    mobile_soup_frames = 0
    labels = []

    for idx, (ts, im) in enumerate(pil_frames):
        pm = _frame_pixel_metrics(im)
        dm = (dom_stats[idx] if dom_stats and idx < len(dom_stats) else {}) or {}
        alive_d = alive_deltas[idx] if alive_deltas and idx < len(alive_deltas) else None

        is_ev = bool(dm.get("is_evidence_doc", False))
        words = int(dm.get("visible_words", 0))
        cards = int(dm.get("card_boxes", 0))
        pills = int(dm.get("pill_badges", 0))
        tiny = int(dm.get("tiny_text_nodes", 0))
        checks = int(dm.get("checkmark_items", 0))

        flags = []
        if not is_ev:
            if words >= vr["non_filing_words_fail"]:
                flags.append(f"WORDS_OVERLOAD({words})")
                clutter_fails += 1
            elif words >= vr["non_filing_words_warn"]:
                flags.append(f"WORDS_DENSE({words})")
                clutter_warns += 1

        if cards >= vr["max_card_boxes_fail"] or pills >= vr["max_pill_badges_fail"] or checks >= 3:
            flags.append(f"SAAS_DASHBOARD(cards={cards},pills={pills})")
            dashboard_frames += 1
        elif cards >= vr["max_card_boxes_warn"] or pills >= vr["max_pill_badges_warn"]:
            flags.append(f"UI_CARDS_BUSY(cards={cards},pills={pills})")
            clutter_warns += 1

        # Pixel-level dashboard / mobile soup check:
        # When live SVG/DOM ground-truth reports 0 card boxes & 0 pills on warm illustrated storybook rooms,
        # trust DOM rather than misclassifying room architecture/mullions as a SaaS dashboard.
        has_clean_live_dom = bool(dm) and dm.get("renderer_hint") in ("svg", "dom") and cards == 0 and pills == 0 and words < vr["non_filing_words_warn"]
        is_flat_ui = pm.get("flat_surface_ratio", 0.5) >= 0.42
        if not has_clean_live_dom and is_flat_ui and pm["mobile_busy_cells_36"] >= 19 and pm["grid_box_index"] >= 8 and not is_ev:
            flags.append(f"DASHBOARD_GRID_CLUTTER(cells={pm['mobile_busy_cells_36']}/36,grid={pm['grid_box_index']},flat={pm['flat_surface_ratio']:.0%})")
            dashboard_frames += 1
        elif not has_clean_live_dom and is_flat_ui and pm["mobile_busy_cells_36"] >= 23 and pm["mobile_edge_ratio"] >= 0.22 and not is_ev:
            flags.append(f"MOBILE_360_SOUP(edge={pm['mobile_edge_ratio']:.2f},cells={pm['mobile_busy_cells_36']}/36)")
            mobile_soup_frames += 1

        if tiny >= 4 and not is_ev:
            flags.append(f"TINY_TEXT({tiny})")
            clutter_warns += 1

        if alive_d is not None and alive_d < vr["alive_frame_diff_threshold"]:
            flags.append(f"DEAD_SLIDE(diff={alive_d:.2f})")

        worlds.append(pm["world"])
        dhashes.append(pm["dhash"])
        lbl = f"t={ts:.1f}s {pm['world']}" + (f" [{flags[0]}]" if flags else " [OK]")
        labels.append(lbl)

        beats.append({
            "t": round(ts, 2),
            "pixel": pm,
            "dom": dm,
            "alive_diff": round(alive_d, 3) if alive_d is not None else None,
            "flags": flags,
        })

    # Style cohesion (ignore single intentional dark intertitle / single map beat; catch true rapid whiplash)
    world_counts: dict[str, int] = {}
    for w_lbl in worlds:
        world_counts[w_lbl] = world_counts.get(w_lbl, 0) + 1
    major_worlds = sorted(k for k, v in world_counts.items() if v >= 2)
    world_jumps = sum(1 for i in range(1, len(worlds)) if worlds[i] != worlds[i - 1])
    unique_worlds = sorted(set(worlds))
    jump_ratio = world_jumps / max(1, len(worlds) - 1) if len(worlds) > 1 else 0.0

    # Alive motion ratio
    alive_ratio = None
    dead_beats = 0
    if alive_deltas:
        dead_beats = sum(1 for d in alive_deltas if d < vr["alive_frame_diff_threshold"])
        alive_ratio = round(1.0 - (dead_beats / max(1, len(alive_deltas))), 3)

    # Cross-episode visual dHash check against channel_memory.json
    dup_visual_matches = []
    if check_memory and dhashes:
        proj_root = out_dir.parent if out_dir and out_dir.name == "qc" else out_dir
        proj_lock = channel_memory.SR.read_project_lock(proj_root) if proj_root else None
        mem_chk = channel_memory.check_against_memory(
            slug=slug, text="", visual_hashes=dhashes,
            style_id=(proj_lock or {}).get("style_id"),
        )
        for m in mem_chk.get("matches", []):
            if m.get("duplicate_visual_tiles", 0) >= 2:
                dup_visual_matches.append({
                    "other_slug": m["other_slug"],
                    "duplicate_tiles": m["duplicate_visual_tiles"],
                })

    issues = []
    if not pil_frames:
        issues.append({"code": "NO_FRAMES", "severity": "FAIL", "msg": "No usable frames to inspect."})
    elif alive_ratio is None or not dom_stats or not all(dom_stats):
        issues.append({"code": "PARTIAL_VISUAL", "severity": "WARN",
                       "msg": "Motion or DOM not measured. Run live render QC to complete visual checks."})
    if clutter_fails >= 2 or dashboard_frames >= 3:
        issues.append({"code": "HTML_DASHBOARD_SLOP", "severity": "FAIL",
                       "msg": f"{dashboard_frames} SaaS/dashboard-like frame(s) and {clutter_fails} word-overloaded frame(s) — simplify to 1 focal visual idea per beat"})
    elif clutter_fails >= 1 or dashboard_frames >= 1 or clutter_warns >= 3:
        issues.append({"code": "VISUAL_CLUTTER_WARN", "severity": "WARN",
                       "msg": f"Dense visual framing ({dashboard_frames} dashboard-like, {clutter_warns} cluttered) — trim boxes/pills/micro-labels"})

    if mobile_soup_frames >= 3:
        issues.append({"code": "MOBILE_LEGIBILITY_RISK", "severity": "WARN",
                       "msg": f"{mobile_soup_frames}/{len(pil_frames)} beats look overcrowded at 360px mobile width — check qc/mobile_sheet.jpg"})

    if alive_ratio is not None and alive_ratio < vr["min_alive_motion_ratio"]:
        issues.append({"code": "DEAD_SLIDESHOW_MOTION", "severity": "WARN",
                       "msg": f"Only {alive_ratio:.0%} of sampled beats show live motion ({dead_beats} frozen slides) — add subtle camera/prop motion"})

    if len(major_worlds) >= 3 and len(unique_worlds) >= 4 and jump_ratio >= vr["max_style_jump_ratio"]:
        issues.append({"code": "STYLE_WHIPLASH", "severity": "WARN",
                       "msg": f"{len(unique_worlds)} distinct visual worlds with {world_jumps} jumps ({', '.join(unique_worlds)}) — unify visual language"})

    if dup_visual_matches:
        top = dup_visual_matches[0]
        issues.append({"code": "RECYCLED_VISUAL_TEMPLATE", "severity": "WARN",
                       "msg": f"{top['duplicate_tiles']} visual beat(s) near-identical to past episode '{top['other_slug']}'"})

    # Score visual_craft_20 (0..20)
    score = 20.0
    score -= min(8.0, dashboard_frames * 2.5 + clutter_fails * 2.0)
    score -= min(3.0, clutter_warns * 0.7)
    score -= min(3.0, mobile_soup_frames * 0.8)
    if alive_ratio is not None and alive_ratio < vr["min_alive_motion_ratio"]:
        score -= 3.0
    if len(major_worlds) >= 3 and len(unique_worlds) >= 4 and jump_ratio >= vr["max_style_jump_ratio"]:
        score -= 2.5
    if dup_visual_matches:
        score -= 2.0
    score = max(0, min(20, round(score)))

    mobile_sheet_path = None
    if out_dir:
        mobile_sheet_path = save_mobile_sheet(pil_frames, labels, out_dir / "mobile_sheet.jpg")

    has_fail = any(i["severity"] == "FAIL" for i in issues)
    has_warn = any(i["severity"] == "WARN" for i in issues)
    status = "FAIL" if has_fail else ("WARN" if has_warn else "PASS")

    report = {
        "status": status,
        "slug": slug,
        "mode": "live" if dom_stats or alive_deltas else "offline",
        "frames_checked": len(pil_frames),
        "visual_craft_20": score,
        "summary": {
            "dashboard_frames": dashboard_frames,
            "clutter_fails": clutter_fails,
            "clutter_warns": clutter_warns,
            "mobile_soup_frames": mobile_soup_frames,
            "alive_motion_ratio": alive_ratio,
            "unique_worlds": unique_worlds,
            "world_jumps": world_jumps,
            "duplicate_visual_matches": dup_visual_matches,
        },
        "issues": issues,
        "mobile_sheet": mobile_sheet_path,
        "beats": beats,
    }

    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "visual_lint.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


def slice_contact_sheet(sheet_path: Path) -> list[tuple[float, Image.Image]]:
    im = Image.open(sheet_path).convert("RGB")
    w, h = im.size
    if "montage" in sheet_path.name.lower():
        cols, rows = 4, 4
    elif h > w * 1.1:
        cols, rows = 3, 3
    elif w > h * 2.5:
        cols, rows = 3, 1
    else:
        cols = 3
        rows = max(1, min(4, round((h / max(1, w)) * 3 * 1.65)))
    tw, th = w // cols, h // rows
    frames = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            hdr = 0 if "montage" in sheet_path.name.lower() else min(28, th // 7)
            crop = im.crop((c * tw, r * th + hdr, (c + 1) * tw, (r + 1) * th))
            if float(np.asarray(crop.convert("L"), dtype=np.float32).mean()) < 10.0:
                continue
            frames.append((float(idx * 5.0), crop))
            idx += 1
    return frames


def main():
    ap = argparse.ArgumentParser(description="REVA Gate 3 Visual Anti-Slop & Mobile Legibility Linter")
    ap.add_argument("target", help="Project directory or contact sheet / montage image")
    ap.add_argument("--sheet", default="", help="Optional explicit contact sheet or montage image")
    ap.add_argument("--out-dir", default="", help="Output directory (defaults to <project>/qc)")
    ap.add_argument("--no-memory", action="store_true")
    args = ap.parse_args()

    t = Path(args.target).resolve()
    if t.is_file():
        sheet = t
        slug = t.parent.parent.name
        out_dir = Path(args.out_dir) if args.out_dir else t.parent
    else:
        slug = t.name
        out_dir = Path(args.out_dir) if args.out_dir else (t / "qc")
        if args.sheet:
            sheet = Path(args.sheet) if Path(args.sheet).is_absolute() else (t / args.sheet)
        else:
            cands = [
                t / "out" / f"{slug}_montage.jpg",
                t / "qc" / "qc_sheet.jpg",
                t / "qc_v3" / "qc_sheet.jpg",
                t / "qc" / "v5_polish" / "qc_sheet.jpg",
            ]
            if (t / "out").is_dir():
                cands = sorted((t / "out").glob("*montage*.jpg"), reverse=True) + cands
            sheet = next((c for c in cands if c.is_file()), None)
            if sheet is None:
                raise SystemExit(f"No contact sheet or montage found in {t}")

    frames = slice_contact_sheet(sheet)
    rep = evaluate_frames(frames, slug=slug, out_dir=out_dir, check_memory=not args.no_memory)
    s = rep["summary"]
    print(f"=== REVA GATE 3: VISUAL ANTI-SLOP LINT ({rep['status']}) ===")
    print(f"  source      {sheet} ({rep['frames_checked']} tiles)")
    print(f"  score       visual_craft={rep['visual_craft_20']}/20")
    print(f"  clutter     dashboard={s['dashboard_frames']}  mobile_soup={s['mobile_soup_frames']}  worlds={','.join(s['unique_worlds'])} (jumps={s['world_jumps']})")
    for iss in rep["issues"]:
        print(f"  [{iss['severity']}] {iss['code']}: {iss['msg']}")
    if rep["mobile_sheet"]:
        print(f"  mobile_360  {rep['mobile_sheet']}")
    if rep["status"] == "FAIL":
        sys.exit(2)


if __name__ == "__main__":
    main()
