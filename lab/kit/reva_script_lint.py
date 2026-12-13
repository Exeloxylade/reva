#!/usr/bin/env python3
"""
reva_script_lint.py — Gate 0 & Gate 1 Automated Script Anti-Slop, Unselfconscious Spoken-Voice,
Primary-Source Receipt, Finance YMYL Safety, and Cross-Episode Originality Linter.

Runs in < 2 seconds with ZERO API calls BEFORE spending 1 RPM on TTS or hours animating.

Usage:
  python lab/kit/reva_script_lint.py projects/<slug> --format long|short
  python lab/kit/reva_script_lint.py path/to/script.txt --format short --out qc/script_lint.json
  python lab/kit/reva_script_lint.py path/to/vo_script.json --format short --strict
"""
import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
ROOT = KIT_DIR.parents[1]
RULES_PATH = KIT_DIR / "anti_slop_rules.json"

if str(KIT_DIR) not in sys.path:
    sys.path.insert(0, str(KIT_DIR))
import reva_brief
import channel_memory  # noqa: E402


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def load_script_input(target: Path, explicit_script: str = "") -> tuple[str, str, list[dict], Path | None]:
    """Return (full_text, source_label, tts_turns, project_dir)."""
    proj_dir = None
    turns: list[dict] = []

    if target.is_dir():
        proj_dir = target.resolve()
        if explicit_script:
            sp = Path(explicit_script)
            if not sp.is_absolute():
                sp = proj_dir / sp
        else:
            txt, rel, turns = channel_memory.canonical_input(proj_dir)
            if not rel:
                raise SystemExit(f"No narration script found under {proj_dir / 'audio'}")
            return txt, str(proj_dir / rel), turns, proj_dir
    else:
        sp = target.resolve()
        if sp.parent.name == "audio":
            proj_dir = sp.parent.parent

    full_text, turns = channel_memory.read_script(sp)
    return full_text, str(sp), turns, proj_dir


def strip_inline_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text)


def split_paragraphs(text: str) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    if len(paras) <= 1:
        paras = [p.strip() for p in text.splitlines() if p.strip()]
    return paras


def split_sentences(text: str) -> list[str]:
    clean = strip_inline_tags(text)
    raw = re.split(r"(?<=[.!?])\s+|\n+", clean)
    return [s.strip() for s in raw if re.search(r"[A-Za-z0-9]", s)]


def count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9$%'-]+", strip_inline_tags(text)))


def infer_target_sec(proj_dir: Path | None, target_min: float = 0.0, target_sec: float = 0.0) -> float:
    if target_sec and float(target_sec) > 0:
        return float(target_sec)
    if target_min and float(target_min) > 0:
        return float(target_min) * 60.0
    if not proj_dir or not proj_dir.is_dir():
        return 0.0
    try:
        brief = reva_brief.read_brief(proj_dir)
        if brief.get("target_sec") and float(brief["target_sec"]) > 0:
            return float(brief["target_sec"])
        if brief.get("target_min") and float(brief["target_min"]) > 0:
            return float(brief["target_min"]) * 60.0
    except (ValueError, OSError, TypeError):
        pass
    treat = proj_dir / "TREATMENT.md"
    if treat.is_file():
        head = treat.read_text(encoding="utf-8-sig", errors="replace")[:2000]
        m_mmss = re.search(r"Target Runtime:\s*\*{0,2}`?~?(\d{1,2}):(\d{2})(?:\s*(?:min|minutes?))?", head, re.I)
        if m_mmss:
            return float(int(m_mmss.group(1)) * 60 + int(m_mmss.group(2)))
        m = re.search(r"Target Runtime:\s*\*{0,2}`?~?([0-9]+(?:\.[0-9]+)?)\s*(min|minutes?|m\b|sec|seconds?|s\b)", head, re.I)
        if m:
            val = float(m.group(1))
            unit = m.group(2).lower()
            return val if unit.startswith("s") else val * 60.0
    return 0.0


def analyze_script(
    text: str,
    fmt: str,
    turns: list[dict] | None = None,
    proj_dir: Path | None = None,
    allow_companions: set[str] | None = None,
    check_memory: bool = True,
    target_min: float = 0.0,
    target_sec: float = 0.0,
) -> dict:
    rules = load_rules()
    sr = rules["script"]
    ar = rules["audio"]
    clean_text = strip_inline_tags(text).replace("’", "'").replace("‘", "'")
    paragraphs = split_paragraphs(clean_text)
    sentences = split_sentences(clean_text)
    word_count = count_words(clean_text)

    if fmt == "auto":
        fmt = "short" if word_count <= 360 else "long"
    cap_fmt = "short" if fmt == "short" else "long"
    plan_wpms = ar.get("planning_wpm", {"long": 150.0, "short": 165.0, "documentary": 142.0})
    plan_wpm = float(plan_wpms.get(fmt, plan_wpms.get(cap_fmt, 150.0)))
    est_sec = round((word_count / max(1.0, plan_wpm)) * 60.0, 1) if word_count > 0 else 0.0
    est_min = round(est_sec / 60.0, 2)
    tgt_sec = infer_target_sec(proj_dir, target_min=target_min, target_sec=target_sec)
    delta_pct = round(((est_sec - tgt_sec) / tgt_sec) * 100.0, 1) if (tgt_sec > 0 and word_count > 0) else None
    target_words_approx = round((tgt_sec / 60.0) * plan_wpm) if tgt_sec > 0 else None
    duration_estimate = {
        "planning_wpm": plan_wpm,
        "estimated_sec": est_sec,
        "estimated_min": est_min,
        "target_sec": round(tgt_sec, 1) if tgt_sec > 0 else None,
        "target_words_approx": target_words_approx,
        "delta_pct": delta_pct,
        "policy": "Estimate duration during scripting; once VO is generated, keep natural 1.00x speed (never apply atempo/speedup/slowdown).",
    }

    issues: list[dict] = []
    line_flags: list[dict] = []

    if delta_pct is not None:
        warn_pct = float(ar.get("script_estimate_warn_pct", 20.0))
        if abs(delta_pct) > warn_pct:
            issues.append({
                "code": "SCRIPT_DURATION_DRIFT",
                "severity": "WARN",
                "msg": (
                    f"Estimated natural 1.00x runtime is {est_min:.2f} min ({word_count} words @ ~{plan_wpm:.0f} WPM) "
                    f"vs target ~{tgt_sec / 60.0:.2f} min ({delta_pct:+.1f}%). "
                    f"Adjust script length before TTS (aim ~{target_words_approx} words) instead of time-stretching VO later."
                ),
            })

    def add_flag(para_idx: int, kind: str, severity: str, snippet: str, message: str):
        line_flags.append({
            "paragraph": para_idx + 1,
            "kind": kind,
            "severity": severity,
            "snippet": snippet[:140],
            "message": message,
        })

    if not re.search(r"\w", clean_text):
        issues.append({"code": "EMPTY_SCRIPT", "severity": "FAIL", "msg": "Narration is empty."})
    story, receipts_score = reva_brief.check(proj_dir, clean_text, issues)

    # Surface structural repetition without forcing a house cadence or a fixed hook.
    prior_lines = {}
    for idx, para in enumerate(paragraphs):
        for sentence in split_sentences(para):
            key = " ".join(re.findall(r"\w+", sentence.casefold()))
            if len(key.split()) < 9:
                continue
            if key in prior_lines:
                add_flag(idx, "repeated_line", "warn", sentence,
                         f"Also in paragraph {prior_lines[key]}. Does this return add new information?")
                issues.append({"code": "REPEATED_LINE", "severity": "WARN",
                               "msg": f"Repeated narration in paragraphs {prior_lines[key]} and {idx + 1}. Check whether the second beat advances the story."})
            prior_lines[key] = idx + 1

    # 1. Antithesis ("Not X — it's Y") detection
    antithesis_hits = []
    for p_idx, para in enumerate(paragraphs):
        spans = []
        for pat in sr["antithesis_patterns"]:
            for m in re.finditer(pat, para, flags=re.IGNORECASE):
                if any(start < m.end() and m.start() < end for start, end in spans):
                    continue
                spans.append(m.span())
                snip = m.group(0).strip()
                antithesis_hits.append({"paragraph": p_idx + 1, "match": snip})
                add_flag(
                    p_idx, "antithesis", "warn", snip,
                    "Classic LLM 'Not X — it's Y' slogan structure. State it plainly or land on a concrete fact instead."
                )

    anti_caps = sr["antithesis_caps"][cap_fmt]
    if len(antithesis_hits) >= anti_caps["fail"]:
        issues.append({"code": "ANTITHESIS_SPAM", "severity": "FAIL",
                       "msg": f"{len(antithesis_hits)} 'Not X — it's Y' slogans (max {anti_caps['fail'] - 1} for {fmt})"})
    elif len(antithesis_hits) >= anti_caps["warn"] > 0:
        issues.append({"code": "ANTITHESIS_WARN", "severity": "WARN",
                       "msg": f"{len(antithesis_hits)} 'Not X — it's Y' slogans (keep <= {anti_caps['warn']})"})

    # 2. LLM Cliché / Essay-Crutch scan
    cliche_hits = []
    weights = {phrase: weight for tier, weight in (("medium", 1), ("high", 2))
               for phrase in sr["cliches_" + tier]}
    if weights:
        phrases = "|".join(map(re.escape, sorted(weights, key=len, reverse=True)))
        for p_idx, para in enumerate(paragraphs):
            for match in re.finditer(r"(?<!\w)(?:" + phrases + r")(?!\w)", para.lower()):
                phrase = match.group()
                weight = weights[phrase]
                cliche_hits.append({"paragraph": p_idx + 1, "phrase": phrase, "weight": weight})
                add_flag(p_idx, "cliche_high" if weight == 2 else "cliche_medium", "warn", phrase,
                         "Consider replacing this phrase with the specific detail it introduces.")
    cliche_score_hits = sum(h["weight"] for h in cliche_hits)
    cliche_caps = sr["cliche_caps"][cap_fmt]
    if cliche_score_hits >= cliche_caps["fail"]:
        issues.append({"code": "LLM_CLICHE_SPAM", "severity": "FAIL",
                       "msg": f"Weighted LLM cliché score {cliche_score_hits} ({len(cliche_hits)} phrases) >= fail cap {cliche_caps['fail']}"})
    elif cliche_score_hits >= cliche_caps["warn"]:
        issues.append({"code": "LLM_CLICHE_WARN", "severity": "WARN",
                       "msg": f"Weighted LLM cliché score {cliche_score_hits} ({len(cliche_hits)} phrases) — trim formulaic phrasing"})

    # 3. Unselfconscious Spoken Grammar vs Over-Polish Detector
    low_full = clean_text.lower()
    formal_hits = []
    for form in sr["formal_uncontracted"]:
        for m in re.finditer(r"\b" + re.escape(form) + r"\b", low_full):
            formal_hits.append(form)
    contraction_count = 0
    for c in sr["spoken_contractions"]:
        contraction_count += len(re.findall(r"\b" + re.escape(c) + r"\b", low_full))

    contraction_denom = contraction_count + len(formal_hits)
    contraction_ratio = (contraction_count / contraction_denom) if contraction_denom > 0 else 1.0

    # Natural spoken markers (unselfconscious spoken English — fragments, casual bridges, there's+plural, prepositions)
    natural_spoken_hits = 0
    for s in sentences:
        for pat in sr["spoken_natural_markers"]:
            if re.search(pat, s, flags=re.IGNORECASE):
                natural_spoken_hits += 1
                break

    # Short punchy fragments (<= 4 words)
    sent_lens = [count_words(s) for s in sentences] or [0]
    fragments = [l for l in sent_lens if 1 <= l <= 4]
    fragment_ratio = len(fragments) / max(1, len(sent_lens))

    # Sentence length burstiness (std dev + coefficient of variation so punchy short dialogue isn't penalized)
    mean_len = sum(sent_lens) / max(1, len(sent_lens))
    sent_std = math.sqrt(sum((x - mean_len) ** 2 for x in sent_lens) / max(1, len(sent_lens)))
    sent_cv = sent_std / max(1.0, mean_len)

    # Cringe self-conscious fake-stutter guard (NEVER cringe!)
    cringe_hits = []
    for p_idx, para in enumerate(paragraphs):
        for pat in sr["cringe_fake_stutter_patterns"]:
            for m in re.finditer(pat, para, flags=re.IGNORECASE):
                cringe_hits.append({"paragraph": p_idx + 1, "match": m.group(0)})
                add_flag(p_idx, "cringe_stutter", "warn", m.group(0),
                         "Check whether this hesitation belongs in the spoken line or a quote.")

    # Neat-bow paragraph ending detector (checks if too many paragraphs end with a tidy rhetorical slogan)
    neat_bow_count = 0
    for p_idx, para in enumerate(paragraphs):
        p_sents = split_sentences(para)
        if not p_sents:
            continue
        last = p_sents[-1]
        is_bow = any(re.search(pat, last, flags=re.IGNORECASE) for pat in sr["antithesis_patterns"])
        if not is_bow and re.search(r"\b(?:is|was)\s+(?:not|never)\b.+\b(?:it's|it is|instead|system|trick|reality|everything)\b", last, re.IGNORECASE):
            is_bow = True
        if is_bow:
            neat_bow_count += 1
    neat_bow_ratio = neat_bow_count / max(1, len(paragraphs))

    targets = sr["spoken_targets"]
    if len(sentences) >= 8 and sent_std < targets["min_sentence_len_std"] and sent_cv < 0.36:
        issues.append({"code": "FLAT_SENTENCE_RHYTHM", "severity": "WARN",
                       "msg": f"Similar sentence lengths (std={sent_std:.1f} words). Read aloud and check whether the explanation flows."})
    if len(paragraphs) >= 4 and neat_bow_ratio > targets["max_neat_bow_ratio"]:
        issues.append({"code": "NEAT_BOW_ENDINGS", "severity": "WARN",
                       "msg": f"{neat_bow_count}/{len(paragraphs)} paragraphs end with a tidy AI slogan — let beats end naturally on concrete details or punchlines"})
    if len(cringe_hits) > targets["max_cringe_stutters"]:
        issues.append({"code": "CRINGE_FAKE_MISTAKE", "severity": "FAIL" if len(cringe_hits) >= 3 else "WARN",
                       "msg": f"{len(cringe_hits)} possible filler(s). Check in context before editing"})

    # 4. Concrete-vs-Slogan Density & Long-Form Human Texture
    concrete_sents = 0
    for s in sentences:
        has_num = bool(re.search(r"\$?\d[\d.,]*\s*(?:%|billion|million|trillion|thousand|b\b|m\b|k\b|x\b)?|\b(?:19|20)\d\d\b", s, re.I))
        has_proper = bool(re.search(r"\b(?:SEC|FOMC|FRED|DOJ|Fed|Form|Rule|Nvidia|Apple|Meta|Barings|Nikkei|Kobe|Singapore|London|Pets\.com|IRS|California)\b", s))
        has_quote = ('"' in s) or ("'" in s and len(re.findall(r"'[^']{8,}'", s)) > 0)
        if has_num or has_proper or has_quote:
            concrete_sents += 1
    concrete_ratio = concrete_sents / max(1, len(sentences))

    # Long-form human texture check (multi-voice skits, quotes, questions, or comedic beats)
    speaker_set = {str(t.get("speaker", "")).strip() for t in (turns or []) if t.get("speaker")}
    # Optional TTS inline vocal-tag balance check (when vo_script.json is provided)
    tts_check = {}
    if turns:
        est_min = max(0.3, word_count / max(1.0, plan_wpm))
        vocal_tag_count = sum(text.count(tg) for tg in ar["tts_vocal_tags"])
        pause_marker_count = sum(text.count(tg) for tg in ar.get("tts_pause_markers", []))
        long_pause_count = text.lower().count("<long pause>")
        short_pause_count = text.lower().count("<short pause>")
        tag_per_min = vocal_tag_count / est_min
        styles = [str(t.get("style", "")).strip().lower() for t in turns]
        max_run = 1
        cur_run = 1
        for i in range(1, len(styles)):
            if styles[i] and styles[i] == styles[i - 1]:
                cur_run += 1
                max_run = max(max_run, cur_run)
            else:
                cur_run = 1
        avg_words_per_turn = round(word_count / max(1, len(turns)), 1)
        # Check vocal register contrast (quiet/hushed vs loud/shocked vs sarcastic/deadpan vs reflective/warm)
        reg_pats = {
            "hushed_quiet": r"\b(?:hushed|whisper|softly|quiet|intimate|leaning in|low-pitched)\b",
            "loud_reveal": r"\b(?:loud|shocked|animated|projecting|electric|urgent|incredulous|rapidly)\b",
            "wry_comedy": r"\b(?:deadpan|sarcas|wry|amused|dry|comedic|breezy|playful|mocking|monotone)\b",
            "reflective_weight": r"\b(?:reflective|solemn|sober|poignant|warm|weight|grounded|vulnerable)\b",
        }
        registers_used = sorted(
            reg for reg, rpat in reg_pats.items()
            if any(re.search(rpat, st) for st in styles if st)
        )
        tts_check = {
            "turns": len(turns),
            "avg_words_per_turn": avg_words_per_turn,
            "speakers": sorted(speaker_set),
            "vocal_tags": vocal_tag_count,
            "pause_markers": pause_marker_count,
            "short_pauses": short_pause_count,
            "long_pauses": long_pause_count,
            "tags_per_min": round(tag_per_min, 2),
            "max_consecutive_identical_styles": max_run,
            "registers_used": registers_used,
        }
        if max_run > ar["max_consecutive_identical_styles"]:
            issues.append({"code": "TTS_STYLE_BOILERPLATE", "severity": "WARN",
                           "msg": f"{max_run} consecutive TTS turns share identical style string — vary beat energy so delivery doesn't sound flat"})
        if tag_per_min > ar["tts_tag_density_per_min"]["max_warn"]:
            issues.append({"code": "TTS_TAG_OVERDOSE", "severity": "WARN",
                           "msg": f"Check whether each performance cue serves the scene ({tag_per_min:.1f}/min)."})
        if word_count >= 400 and avg_words_per_turn > 78.0:
            issues.append({"code": "TTS_LONG_TURNS", "severity": "WARN",
                           "msg": f"Average {avg_words_per_turn:.0f} words/turn — split turns at emotional/pacing pivots (15-55w + punchy 2-10w reveal turns) so Gemini 3.8 TTS acting stays expressive."})
        if word_count >= 400 and long_pause_count == 0 and not any(t.get("pause_after_sec") for t in turns):
            issues.append({"code": "TTS_NO_LONG_PAUSES", "severity": "WARN",
                           "msg": "Long TTS script has 0 <long pause> markers or pause_after_sec breaks — add real breaks before twists, big numbers, and chapter beats so narration breathes."})
        if word_count >= 400 and len(registers_used) < 3:
            issues.append({"code": "TTS_NARROW_EXPRESSION", "severity": "WARN",
                           "msg": f"Only {len(registers_used)}/4 vocal registers detected ({', '.join(registers_used) or 'none'}) — mix hushed setups, projected reveals, wry deadpan, and reflective weight for natural 6-8 LU expression."})

    # 5. Primary-Source Receipts & Finance YMYL Policy Check
    ymyl_hits = []
    for p_idx, para in enumerate(paragraphs):
        for pat in sr["ymyl_financial_advice_redflags"]:
            m = re.search(pat, para, flags=re.IGNORECASE)
            if m:
                ymyl_hits.append({"paragraph": p_idx + 1, "match": m.group(0)})
                add_flag(p_idx, "ymyl_advice", "fail", m.group(0),
                         "Check expert claims and recommendations. Explain the mechanism without posing as an advisor.")
    if ymyl_hits:
        issues.append({"code": "YMYL_ADVICE_RISK", "severity": "FAIL",
                       "msg": f"{len(ymyl_hits)} direct financial-advice phrase(s) detected"})

    unattributed_allegations = []
    for p_idx, para in enumerate(paragraphs):
        low = para.lower()
        has_alleg = any(k in low for k in sr["allegation_keywords"])
        has_attr = any(k in low for k in sr["attribution_markers"])
        if has_alleg and not has_attr:
            unattributed_allegations.append(p_idx + 1)
            add_flag(p_idx, "unattributed_allegation", "warn", para[:90],
                     "Regulatory/legal allegation lacks source attribution ('according to public filings / reports') in this paragraph.")
    if unattributed_allegations:
        issues.append({"code": "UNATTRIBUTED_ALLEGATION", "severity": "WARN",
                       "msg": f"Paragraph(s) {unattributed_allegations} mention probes/fraud/fines without explicit source attribution"})

    # Check physical receipt assets in project folder
    receipt_files = []
    if proj_dir and proj_dir.is_dir():
        for folder in ("assets/docs", "research", "assets/filings"):
            d = proj_dir / folder
            if d.is_dir():
                receipt_files.extend([str(p.relative_to(proj_dir)) for p in d.rglob("*") if p.is_file() and p.stat().st_size > 0])
    citation_mentions = sum(1 for k in sr["attribution_markers"] if k in low_full)

    # 6. Cross-Episode Channel Memory Check
    mem_res = {"status": "SKIPPED", "max_overlap_score": 0.0, "matches": [], "reasons": []}
    if check_memory:
        slug = proj_dir.name if proj_dir else "standalone"
        vhashes = channel_memory.extract_visual_hashes(proj_dir) if proj_dir else []
        proj_lock = channel_memory.SR.read_project_lock(proj_dir) if proj_dir else None
        mem_res = channel_memory.check_against_memory(
            slug=slug, text=clean_text, visual_hashes=vhashes,
            allow_companions=allow_companions, story=story,
            style_id=(proj_lock or {}).get("style_id"),
        )
        if mem_res["status"] == "FAIL":
            issues.append({"code": "CHANNEL_REPETITION_FAIL", "severity": "FAIL", "msg": "; ".join(mem_res["reasons"])})
        elif mem_res["status"] == "WARN":
            issues.append({"code": "CHANNEL_REPETITION_WARN", "severity": "WARN", "msg": "; ".join(mem_res["reasons"])})

    # 7. Compute Transparent 20-Point Sub-Scores for the Authenticity Scorecard
    # Pillar A: Script Human-ness (0..20)
    script_score = 20.0
    script_score -= min(8.0, len(antithesis_hits) * (3.0 if cap_fmt == "short" else 1.8))
    script_score -= min(7.0, cliche_score_hits * (1.8 if cap_fmt == "short" else 0.9))
    if len(sentences) >= 8 and sent_std < targets["min_sentence_len_std"] and sent_cv < 0.36:
        script_score -= 2.0
    if len(paragraphs) >= 4 and neat_bow_ratio > targets["max_neat_bow_ratio"]:
        script_score -= 2.0
    if cringe_hits:
        script_score -= min(6.0, len(cringe_hits) * 3.0)
    script_score = max(0, round(script_score))

    # Evidence reflects linked claims only. Style, citations and file counts earn no credit.
    if receipts_score is not None and (ymyl_hits or unattributed_allegations):
        receipts_score = max(0, receipts_score - 6 * len(ymyl_hits) - 2 * len(unattributed_allegations))

    # Pillar E (Script/Memory portion): Originality & Policy Safety (0..20)
    orig_score = 20.0
    ov = float(mem_res.get("max_overlap_score", 0.0))
    if ov > 0.08:
        orig_score -= min(14.0, (ov - 0.08) * 65.0)
    if ymyl_hits:
        orig_score -= 6.0
    orig_score = max(0, min(20, round(orig_score)))

    if not check_memory or not mem_res.get("compared_projects"):
        orig_score = None
    has_fail = any(i["severity"] == "FAIL" for i in issues)
    has_warn = any(i["severity"] == "WARN" for i in issues)
    status = "FAIL" if has_fail else ("WARN" if has_warn else "PASS")

    return {
        "status": status,
        "format": fmt,
        "word_count": word_count,
        "paragraph_count": len(paragraphs),
        "sentence_count": len(sentences),
        "duration_estimate": duration_estimate,
        "scores": {
            "script_humanness_20": script_score,
            "primary_receipts_20": receipts_score,
            "originality_policy_20": orig_score,
        },
        "metrics": {
            "antithesis_count": len(antithesis_hits),
            "cliche_count": len(cliche_hits),
            "cliche_weighted": cliche_score_hits,
            "contraction_ratio": round(contraction_ratio, 3),
            "formal_uncontracted_count": len(formal_hits),
            "spoken_contraction_count": contraction_count,
            "natural_spoken_markers": natural_spoken_hits,
            "fragment_ratio": round(fragment_ratio, 3),
            "sentence_len_mean": round(mean_len, 1),
            "sentence_len_std": round(sent_std, 1),
            "neat_bow_ratio": round(neat_bow_ratio, 3),
            "cringe_stutter_count": len(cringe_hits),
            "concrete_sentence_ratio": round(concrete_ratio, 3),
            "receipt_file_count": len(receipt_files),
            "citation_mentions": citation_mentions,
            "ymyl_advice_hits": len(ymyl_hits),
        },
        "tts_preflight": tts_check,
        "channel_memory": mem_res,
        "issues": issues,
        "antithesis_hits": antithesis_hits,
        "cliche_hits": cliche_hits,
        "line_flags": line_flags[:80],
        "paragraphs": paragraphs,
    }


def score_summary(scores):
    fields = (("wording", "script_humanness_20"), ("links", "primary_receipts_20"),
              ("originality", "originality_policy_20"))
    return "  ".join(f"{name}=" + ("unscored" if scores[key] is None else f"{scores[key]}/20")
                     for name, key in fields)


def main():
    ap = argparse.ArgumentParser(description="REVA Gate 0/1 Script Anti-Slop & Spoken-Voice Linter")
    ap.add_argument("target", help="Project directory or script (.txt / vo_script.json)")
    ap.add_argument("--script", default="", help="Optional explicit script path inside project")
    ap.add_argument("--format", choices=["auto", "long", "short", "documentary"], default="auto")
    ap.add_argument("--target-min", type=float, default=0.0, help="Optional target runtime in minutes for script word-budget estimation")
    ap.add_argument("--target-sec", type=float, default=0.0, help="Optional target runtime in seconds for script word-budget estimation")
    ap.add_argument("--allow-companion", default="", help="Comma-separated companion slugs (e.g. Short promo of Long)")
    ap.add_argument("--no-memory", action="store_true", help="Skip cross-episode channel memory check")
    ap.add_argument("--no-write", action="store_true", help="Read-only TTS preflight")
    ap.add_argument("--out", default="", help="Output JSON report path (defaults to <project>/qc/script_lint.json)")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as FAIL")
    args = ap.parse_args()

    target = Path(args.target)
    text, src_label, turns, proj_dir = load_script_input(target, args.script)
    if args.no_write and proj_dir and re.fullmatch(r"(?:ch\d+_script|tts_half_\w+)\.json", target.name):
        # A chapter must be judged against the whole episode's opening, ending and claims.
        combined, source, combined_turns = channel_memory.canonical_input(proj_dir)
        if target.match(Path(source).name):
            text, src_label, turns = combined, source, combined_turns
    allow = {s.strip() for s in args.allow_companion.split(",") if s.strip()}

    report = analyze_script(
        text=text,
        fmt=args.format,
        turns=turns,
        proj_dir=proj_dir,
        allow_companions=allow,
        check_memory=not args.no_memory,
        target_min=args.target_min,
        target_sec=args.target_sec,
    )
    report["source"] = src_label
    if args.no_write and proj_dir and report["status"] != "FAIL" and not (proj_dir / "script_brief.json").is_file():
        report["status"] = "FAIL"
        report["issues"].append({"code": "PRODUCTION_BRIEF", "severity": "FAIL",
                                 "msg": "Prepare the episode brief before generating audio."})

    out_path = Path(args.out) if args.out else ((proj_dir / "qc" / "script_lint.json") if proj_dir else None)
    if args.no_write or (args.no_memory and not args.out):
        out_path = None
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    m = report["metrics"]
    sc = report["scores"]
    print(f"=== REVA GATE 1: SCRIPT ANTI-SLOP & SPOKEN-VOICE LINT ({report['status']}) ===")
    print(f"  source      {src_label} ({report['format']}, {report['word_count']} words, {report['sentence_count']} sentences)")
    de = report.get("duration_estimate") or {}
    if de.get("estimated_sec"):
        tgt_note = (
            f" [target ~{de['target_sec'] / 60.0:.2f}m (~{de['target_words_approx']}w), {de['delta_pct']:+.1f}%]"
            if de.get("target_sec")
            else ""
        )
        print(f"  est_runtime ~{de['estimated_min']:.2f} min ({de['estimated_sec']:.0f}s) @ natural 1.00x (~{de['planning_wpm']:.0f} WPM){tgt_note}")
    print(f"  scores      {score_summary(sc)}")
    print(f"  slop_tics   antithesis={m['antithesis_count']}  cliches={m['cliche_count']} (wt={m['cliche_weighted']})  cringe_stutters={m['cringe_stutter_count']}")
    print(f"  spoken_feel contractions={m['contraction_ratio']:.0%} ({m['spoken_contraction_count']}/{m['spoken_contraction_count'] + m['formal_uncontracted_count']})  spoken_markers={m['natural_spoken_markers']}  frag={m['fragment_ratio']:.0%}  len_std={m['sentence_len_std']}")
    print(f"  receipts    files={m['receipt_file_count']}  citations={m['citation_mentions']}  concrete={m['concrete_sentence_ratio']:.0%}  ymyl_flags={m['ymyl_advice_hits']}")
    mem = report["channel_memory"]
    if mem.get("status") != "SKIPPED":
        top_m = mem["matches"][0] if mem.get("matches") else None
        extra = f" (top vs {top_m['other_slug']}: {top_m['overlap_score']:.0%})" if top_m else ""
        print(f"  memory      {mem['status']}  max_overlap={mem.get('max_overlap_score', 0):.0%}{extra}")
    for iss in report["issues"]:
        print(f"  [{iss['severity']}] {iss['code']}: {iss['msg']}")
    if out_path:
        print(f"  report      {out_path}")

    if report["status"] == "FAIL" or (args.strict and report["status"] == "WARN"):
        sys.exit(2)


if __name__ == "__main__":
    main()
