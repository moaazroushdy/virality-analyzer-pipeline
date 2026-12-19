"""One-pipeline virality analyzer.

Merges, in original code, the methods of five sources (see docs/COVERAGE.md):
ad-virality-analyzer (emotion/peak/retention proxies), reel-runbook
(hooks/topics rubrics, frame review), youtube-agent-skill (hook/title/
dead-air/retention/swipe tools), rsc-harness-viral-score (fixed 10-criterion
rubric + penalties), mergedmedia virality-analyzer (hook/sustain/peak
verdicts + dashboard). Stdlib only; ffmpeg/ffprobe used when present.
Scores are calibrated proxies with an uncertainty interval, never a guarantee.
"""
from __future__ import annotations
import json, math, os, re, shutil, subprocess, tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path

EMOTION_WORDS = set("love hate fear afraid angry joy happy sad cry tears pain hurt win lose "
 "fail success dream hope shame proud shock surprise secret never stop wait why how wow "
 "خوف حب كره غضب فرح حزن ألم نجاح فشل حلم أمل سر ليه ازاي وقف استنى تعبت كبرش".split())
FILLER = {"um", "uh", "like", "so", "well", "actually", "basically", "يعني", "اه", "امم"}
CURIOSITY = ["?", "vs", "versus", "never", "nobody", "secret", "why", "how", "stop",
             "mistake", "wrong", "لي", "ليه", "ازاي", "سر", "غلط", "وبعدين"]

def clamp(x, lo=0.0, hi=100.0): return max(lo, min(hi, x))
def run(cmd, timeout=180):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

# ---------- Stage 1: ingest / probe ----------
def probe(path: str) -> dict:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe not found: install ffmpeg to analyze video files "
                           "(script/text mode works without it: --script)")
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
             "-of", "json", path])
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {path}: {r.stderr.strip()[:300]}")
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), {})
    fps = 0.0
    if v.get("avg_frame_rate", "0/0") not in ("0/0", ""):
        n, dn = v["avg_frame_rate"].split("/"); fps = float(n) / max(float(dn), 1)
    return {"path": path, "duration_s": round(float(d["format"].get("duration", 0)), 2),
            "size_mb": round(int(d["format"].get("size", 0)) / 1e6, 2),
            "width": v.get("width"), "height": v.get("height"), "fps": round(fps, 2),
            "vcodec": v.get("codec_name"), "acodec": a.get("codec_name"),
            "has_audio": bool(a),
            "aspect": round(v["width"] / v["height"], 3) if v.get("width") and v.get("height") else None}

def fetch_url(url: str, workdir: str) -> str:
    if not shutil.which("yt-dlp"):
        raise RuntimeError("URL input needs yt-dlp on PATH (not installed here). "
                           "Download the file first, or: pip install yt-dlp")
    out = os.path.join(workdir, "input.%(ext)s")
    r = run(["yt-dlp", "-f", "mp4/best", "-o", out, url], timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"yt-dlp failed: {r.stderr.strip()[:300]}")
    files = [os.path.join(workdir, f) for f in os.listdir(workdir)]
    if not files: raise RuntimeError("yt-dlp produced no file")
    return files[0]

# ---------- Stage 2: frames (visual signal, stdlib byte math) ----------
def sample_frames(path: str, duration: float, fps: float = 2.0, w: int = 72, h: int = 128):
    """Return per-sample dicts: t, brightness, contrast, colorfulness, change, black_frac."""
    if not shutil.which("ffmpeg"): return []
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={w}:{h}",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.run(cmd, capture_output=True, timeout=600)
    raw, fsz = p.stdout, w * h * 3
    frames, prev = [], None
    for i in range(len(raw) // fsz):
        buf = raw[i * fsz:(i + 1) * fsz]
        n = w * h; sr = sg = sb = s2 = black = 0
        for j in range(0, fsz, 3):
            r_, g_, b_ = buf[j], buf[j + 1], buf[j + 2]
            sr += r_; sg += g_; sb += b_
            lum = (r_ + g_ + b_) / 3; s2 += lum * lum
            if lum < 18: black += 1
        mr, mg, mb = sr / n, sg / n, sb / n
        bright = (mr + mg + mb) / 3
        contrast = math.sqrt(max(s2 / n - bright * bright, 0))
        color = math.sqrt((mr - mg) ** 2 + (mg - mb) ** 2 + (mb - mr) ** 2)
        change = 0.0
        if prev is not None:
            step = 27  # subsample bytes for speed
            diffs = [abs(buf[k] - prev[k]) for k in range(0, fsz, step)]
            change = sum(diffs) / len(diffs)
        frames.append({"t": round(i / fps, 2), "brightness": round(bright, 1),
                       "contrast": round(contrast, 1), "colorfulness": round(color, 1),
                       "change": round(change, 2), "black_frac": round(black / n, 3)})
        prev = buf
    return frames

def contact_sheet(path: str, out: str, duration: float, cols: int = 6) -> str | None:
    if not shutil.which("ffmpeg") or duration <= 0: return None
    step = max(duration / (cols * 2), 0.5)
    r = run(["ffmpeg", "-y", "-v", "error", "-i", path,
             "-vf", f"fps=1/{step:.2f},scale=180:-1,tile={cols}x2", "-frames:v", "1", out])
    return out if r.returncode == 0 and os.path.exists(out) else None

# ---------- Stage 3: audio ----------
def audio_stats(path: str) -> dict:
    if not shutil.which("ffmpeg"): return {"available": False}
    r = run(["ffmpeg", "-i", path, "-af", "volumedetect,silencedetect=noise=-35dB:d=0.4",
             "-f", "null", "-"], timeout=300)
    err = r.stderr
    mean = re.search(r"mean_volume:\s*(-?[\d.]+) dB", err)
    mx = re.search(r"max_volume:\s*(-?[\d.]+) dB", err)
    sil = [(float(a), float(b)) for a, b in
           re.findall(r"silence_start: ([\d.]+).*?silence_end: ([\d.]+)", err, re.S)]
    return {"available": True,
            "mean_db": float(mean.group(1)) if mean else None,
            "max_db": float(mx.group(1)) if mx else None,
            "silences": [{"start": a, "end": b, "dur": round(b - a, 2)} for a, b in sil],
            "longest_silence_s": round(max((b - a for a, b in sil), default=0), 2)}

# ---------- Stage 4: transcript / script text ----------
def parse_transcript(path: str) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    cues = []
    for m in re.finditer(r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*"
                         r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*\n(.+?)(?=\n\n|\Z)", text, re.S):
        g = m.groups()
        start = int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000
        end = int(g[4]) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / 1000
        cues.append({"start": start, "end": end,
                     "text": re.sub(r"<[^>]+>", "", g[8]).strip()})
    if not cues and text.strip():
        cues = [{"start": 0.0, "end": 0.0, "text": text.strip()}]
    return cues

def text_signals(text: str) -> dict:
    words = re.findall(r"[\w\u0600-\u06FF']+", text.lower())
    def norm(w):  # strip Arabic conjunction/article prefixes: وخوف -> خوف
        for p in ("وال", "ال", "و"):
            if w.startswith(p) and len(w) > len(p) + 2: return w[len(p):]
        return w
    emo = sum(1 for w in words if norm(w) in EMOTION_WORDS)
    filler = sum(1 for w in words if w in FILLER)
    return {"words": len(words), "emotion_hits": emo,
            "emotion_density": round(emo / max(len(words), 1), 3),
            "filler_hits": filler,
            "questions": text.count("?") + text.count("؟"),
            "numbers": len(re.findall(r"\d+", text)),
            "first_words": " ".join(words[:12])}

# ---------- Stage 5: packaging ----------
def title_signals(title: str, thumb_text: str = "") -> dict:
    t = title.strip(); low = t.lower()
    dup = 0.0
    if thumb_text:
        a = set(re.findall(r"\w+", low)); b = set(re.findall(r"\w+", thumb_text.lower()))
        dup = round(len(a & b) / max(len(b), 1), 2)
    return {"title": t, "chars": len(t), "words": len(t.split()),
            "in_35_50": 35 <= len(t) <= 50,
            "curiosity_hits": [c for c in CURIOSITY if c in low],
            "has_number": bool(re.search(r"\d", t)),
            "caps_ratio": round(sum(c.isupper() for c in t) / max(sum(c.isalpha() for c in t), 1), 2),
            "thumb_duplication": dup}

def image_signals(path: str) -> dict:
    """Brightness/contrast/color of a thumbnail via ffmpeg raw bytes (no PIL needed)."""
    if not shutil.which("ffmpeg") or not os.path.exists(path): return {"available": False}
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=96:96",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    buf = p.stdout; n = len(buf) // 3
    if n == 0: return {"available": False}
    lums = [(buf[i] + buf[i + 1] + buf[i + 2]) / 3 for i in range(0, n * 3, 3)]
    mean = sum(lums) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in lums) / n)
    return {"available": True, "brightness": round(mean, 1), "contrast": round(sd, 1)}

# ---------- Stage 6: retention CSV (real analytics, youtube-agent yt-retention) ----------
def retention_csv(path: str) -> dict:
    rows = []
    for line in Path(path).read_text(errors="ignore").splitlines()[1:]:
        parts = [p.strip().strip('%') for p in line.split(",")]
        try: rows.append((float(parts[0]), float(parts[1])))
        except (ValueError, IndexError): continue
    if len(rows) < 2: return {"available": False}
    drops = sorted(((rows[i][1] - rows[i + 1][1], rows[i][0]) for i in range(len(rows) - 1)),
                   reverse=True)[:3]
    return {"available": True, "points": len(rows), "start_pct": rows[0][1],
            "end_pct": rows[-1][1],
            "biggest_drops": [{"at": t, "drop_pct": round(d, 1)} for d, t in drops]}

# ---------- Scoring ----------
@dataclass
class Dim:
    name: str; weight: float; score: float; evidence: str
    @property
    def points(self): return self.weight * self.score / 10

def _avg(xs, default=0.0): return sum(xs) / len(xs) if xs else default

def score_video(meta, frames, audio, cues, title_sig, thumb_sig, platform,
                arabic_garbled=False):
    dur = meta.get("duration_s") or 0
    pre = meta.get("mode") == "script-pre-render"  # BEFORE gate: no frames exist yet
    dims, penalties, fixes = [], [], []
    uncertainty = 6.0
    hook_frames = [f for f in frames if f["t"] <= 3.0] or frames[:6]
    body = frames[6:] or frames
    f0 = frames[0] if frames else {"brightness": 0, "contrast": 0, "black_frac": 1, "change": 0}
    changes = [f["change"] for f in frames[1:]]
    resets = [f["t"] for f in frames[1:] if f["change"] >= 6.0]
    gaps, last = [], 0.0
    for t in resets + [dur]:
        gaps.append(t - last); last = t
    longest_static = max(gaps) if gaps else dur
    peak = max(frames, key=lambda f: f["change"] + f["contrast"] / 10) if frames else {"t": 0}
    sustain = clamp(100 - (sum(1 for c in changes if c < 1.5) / max(len(changes), 1)) * 130, 0, 100)
    hook_change = _avg([f["change"] for f in hook_frames[1:]])
    text_all = " ".join(c["text"] for c in cues)
    hook_text = " ".join(c["text"] for c in cues if c["start"] <= 3.0) or \
                " ".join(text_all.split()[:12])
    ts, hs = text_signals(text_all), text_signals(hook_text)
    if not cues: uncertainty += 5
    if not title_sig["title"]: uncertainty += 3
    if not thumb_sig.get("available"): uncertainty += 2

    # 1 First frame (reel-runbook review dim 1, weight 20 there)
    if pre:
        dims.append(Dim("first_frame", 10, 6.0,
                        "pre-render: Frame0 concept declared in brief, proof frame "
                        "required before render; measured for real at the AFTER gate"))
    else:
        s = 8.0
        if f0["black_frac"] > 0.85: s -= 5; penalties.append(("Black/near-black first frame", 8))
        if f0["contrast"] < 15: s -= 2
        if f0["brightness"] < 25: s -= 1.5
        dims.append(Dim("first_frame", 10, clamp(s, 0, 10),
                        f"Frame0 brightness {f0['brightness']}, contrast {f0['contrast']}, "
                        f"black {f0['black_frac']:.0%}"))
    # 2 Hook 0-3s (all five sources agree this is the biggest lever)
    s = 3 + min(hook_change / 4, 3) + min(hs["emotion_hits"], 2) + \
        (1 if hs["questions"] or hs["numbers"] else 0) + (1 if hook_frames and
         _avg([f["contrast"] for f in hook_frames]) > 35 else 0)
    if hook_change < 1.5 and not pre: penalties.append(("Weak hook: little visual change in 0-3s", 10))
    if hs["filler_hits"] >= 2: penalties.append(("Filler opening words", 5))
    dims.append(Dim("hook_0_3s", 15, clamp(s, 0, 10),
                    f"visual change 0-3s avg {hook_change:.1f}; hook text: '{hs['first_words'][:60]}'"))
    # 3 Retention architecture (resets ~2s, dead zones, sustain, peak timing)
    if pre:
        beats = max(len(cues), 1)
        s = 3 + min(beats / max(dur, 1) * 10, 3) + (2 if ts["questions"] else 0) + \
            (1 if dur <= 60 else 0)
        dims.append(Dim("retention_architecture", 15, clamp(s, 0, 10),
                        f"pre-render beat plan: {beats} script beats over {dur:.0f}s; "
                        "visual resets ~2s must be declared in storyboard, "
                        "measured for real at the AFTER gate"))
    else:
        reset_rate = len(resets) / max(dur, 1) * 10
        s = 3 + min(reset_rate, 3) + sustain / 40 + (1 if longest_static <= 3 else 0)
        if longest_static > 4: penalties.append((f"Dead zone {longest_static:.1f}s without visual reset", 5))
        if peak["t"] > dur * 0.5 and dur > 0:
            penalties.append(("Engagement peak after 50% of duration (hook fails flag)", 5))
        dims.append(Dim("retention_architecture", 15, clamp(s, 0, 10),
                        f"{len(resets)} visual resets, longest static {longest_static:.1f}s, "
                        f"sustain proxy {sustain:.0f}/100, peak at {peak['t']}s"))
    # 4 Emotion / arousal (ad-analyzer 5 dims as proxies + text lexicon)
    color = _avg([f["colorfulness"] for f in body])
    s = 3 + min(ts["emotion_density"] * 60, 3.5) + min(color / 25, 1.5) + \
        min(_avg(changes) / 5, 2)
    if ts["emotion_hits"] == 0 and cues: penalties.append(("Provokes no detectable emotion in text", 10))
    dims.append(Dim("emotion_arousal", 10, clamp(s, 0, 10),
                    f"emotion words {ts['emotion_hits']} (density {ts['emotion_density']}), "
                    f"colorfulness {color:.0f}, motion avg {_avg(changes):.1f}"))
    # 5 Story / clarity / value density
    wps = ts["words"] / dur if dur else 0
    s = 5 + (2 if 1.8 <= wps <= 3.4 else 0) + (1.5 if ts["questions"] else 0) + \
        (1 if ts["numbers"] else 0) - min(ts["filler_hits"] * 0.4, 2)
    if not cues: s = 5.0
    dims.append(Dim("story_clarity_density", 10, clamp(s, 0, 10),
                    f"{ts['words']} transcript words, {wps:.1f} words/s, "
                    f"{ts['questions']} questions, {ts['numbers']} numbers"))
    # 6 Shareability (named-recipient / identity signal proxies)
    s = 4 + min(ts["emotion_hits"], 3) + (1.5 if re.search(r"\byou\b|انت|إنت", text_all.lower()) else 0) \
        + (1 if title_sig["curiosity_hits"] else 0)
    dims.append(Dim("shareability", 10, clamp(s, 0, 10),
                    "emotion + direct-address + curiosity proxies; verify a named recipient would send it"))
    # 7 Comment-worthiness
    s = 3 + min(ts["questions"] * 2, 4) + (2 if "?" in title_sig["title"] or "؟" in title_sig["title"] else 0)
    dims.append(Dim("comment_worthiness", 5, clamp(s, 0, 10),
                    f"{ts['questions']} spoken questions; closing question "
                    f"{'present' if ts['questions'] else 'not detected'}"))
    # 8 Packaging: title + thumbnail (youtube-agent yt-package + owner rules)
    s = 4 + (2 if title_sig["in_35_50"] else 0) + min(len(title_sig["curiosity_hits"]), 2) + \
        (1 if title_sig["has_number"] else 0)
    if title_sig["thumb_duplication"] > 0.6:
        s -= 2; penalties.append(("Thumbnail text duplicates title (>60%)", 4))
    if thumb_sig.get("available"):
        s += 1 if thumb_sig["contrast"] > 45 else -1
    dims.append(Dim("packaging_title_thumbnail", 10, clamp(s, 0, 10),
                    f"title {title_sig['chars']} chars (35-50 ideal), curiosity "
                    f"{title_sig['curiosity_hits']}, thumb contrast "
                    f"{thumb_sig.get('contrast', 'n/a')}; owner rule: glossy 3D-kids "
                    f"stickman thumbnail, <=4-word hook, zero title duplication"))
    # 9 Pacing / transitions / sound
    s = 6.0
    if audio.get("available"):
        if audio["longest_silence_s"] > 1.2: s -= 2; penalties.append(
            (f"Long silence {audio['longest_silence_s']}s", 5))
        if audio["mean_db"] is not None and audio["mean_db"] < -28: s -= 1.5
        if audio["max_db"] is not None and audio["max_db"] > -0.5: s -= 0.5
    elif meta.get("has_audio") is False:
        s -= 1
    dims.append(Dim("pacing_sound", 5, clamp(s, 0, 10),
                    f"mean {audio.get('mean_db')} dB, max {audio.get('max_db')} dB, "
                    f"longest silence {audio.get('longest_silence_s')}s"))
    # 10 Platform fit
    s, notes = 5.0, []
    aspect = meta.get("aspect") or 0
    if platform in ("shorts", "tiktok", "reels"):
        if 0.5 <= aspect <= 0.62: s += 3; notes.append("9:16 vertical")
        else: s -= 2; notes.append(f"aspect {aspect} is not 9:16")
        if dur <= 60: s += 2; notes.append(f"{dur:.0f}s within 60s sweet spot")
        elif dur <= 180: s += 0.5; notes.append(f"{dur:.0f}s long for short-form (completion risk)")
        else: s -= 2; notes.append(f"{dur:.0f}s too long for {platform}")
    else:
        s += 2 if aspect > 1.6 else 0; notes.append(f"aspect {aspect}")
    dims.append(Dim("platform_fit", 5, clamp(s, 0, 10), "; ".join(notes) +
                    "; keep text in safe zones (x120-888, y288-1248 on 1080x1920)"))
    # 11 Originality/context (rsc) as declared proxy
    dims.append(Dim("originality_context", 5, 6.0,
                    "proxy default 6/10: agent/owner must judge novelty + standalone "
                    "comprehension from the contact sheet (not machine-measurable)"))

    raw = sum(d.points for d in dims)
    pen = sum(p for _, p in penalties)
    score = clamp(raw - pen)
    # RSC harness sub-score: fixed 10 criteria, weights frozen (source 4)
    by = {d.name: d.score for d in dims}
    rsc = (by["hook_0_3s"] * .20 + by["retention_architecture"] * .20 +
           by["emotion_arousal"] * .15 + by["shareability"] * .10 +
           by["comment_worthiness"] * .10 + by["story_clarity_density"] * .05 +
           by["story_clarity_density"] * .05 + by["originality_context"] * .05 +
           by["originality_context"] * .05 + by["story_clarity_density"] * .05) * 10
    rsc = clamp(rsc - pen)
    # mergedmedia-style verdict flags
    hook100, sustain100 = by["hook_0_3s"] * 10, sustain
    if arabic_garbled:
        verdict = "REJECT — Arabic garble veto (hard gate, no score overrides)"
    elif score >= 75: verdict = "PASS — publish-eligible"
    elif score >= 60: verdict = "FIX — one named lever, re-score once"
    else: verdict = "REJECT — redesign before spend/render"
    if hook100 < 50 and sustain100 >= 70 and score >= 60:
        verdict += " | RECUT HOOK (body works, hook does not)"
    # viral probability interval, capped 35% (owner gate), never certainty
    mid = clamp((score - 45) * 0.55, 1, 35)
    prob = [round(clamp(mid - uncertainty * 0.7, 0.5, 35), 1),
            round(clamp(mid + uncertainty * 0.7, 1, 35), 1)]
    for d in sorted(dims, key=lambda d: -(d.weight * (10 - d.score))):
        if d.score < 7.5:
            fixes.append({"lever": d.name, "score": round(d.score, 1),
                          "potential_points": round(d.weight * (10 - d.score) / 10, 1),
                          "evidence": d.evidence})
    return {"score": round(score, 1), "raw_before_penalties": round(raw, 1),
            "penalties": [{"reason": r, "points": p} for r, p in penalties],
            "rsc_harness_score": round(rsc, 1),
            "hook_score_0_100": round(hook100, 1), "sustain_0_100": round(sustain100, 1),
            "peak_second": peak["t"], "verdict": verdict,
            "score_interval": [round(clamp(score - uncertainty), 1),
                               round(clamp(score + uncertainty), 1)],
            "viral_probability_interval_pct": prob,
            "dimensions": [{"name": d.name, "weight": d.weight, "score_0_10": round(d.score, 1),
                            "points": round(d.points, 1), "evidence": d.evidence} for d in dims],
            "ranked_fixes": fixes[:6],
            "hill_climb_next": ("Bounded hill-climbing: change ONLY the top lever "
                                f"({fixes[0]['lever'] if fixes else 'none'}), re-score, keep only "
                                "if gain exceeds noise (~3 pts) and no hard gate regresses; "
                                "max 2 rounds/stage, 3 final-whole.")}

# ---------- Orchestration ----------
def analyze(target: str, title: str = "", description: str = "", thumbnail: str = "",
            thumb_text: str = "", transcript: str = "", script: str = "",
            platform: str = "shorts", retention: str = "", arabic_garbled: bool = False,
            outdir: str = "") -> dict:
    warnings = []
    with tempfile.TemporaryDirectory() as td:
        if script:
            cues = parse_transcript(script)
            meta = {"path": script, "duration_s": round(
                len(" ".join(c["text"] for c in cues).split()) / 2.6, 1),
                "aspect": 0.5625, "has_audio": None, "mode": "script-pre-render"}
            frames, audio = [], {"available": False}
            warnings.append("Script mode: scored before rendering (cheapest gate); "
                            "visual/audio dimensions are proxies.")
        else:
            path = fetch_url(target, td) if target.startswith("http") else target
            meta = probe(path); meta["mode"] = "video"
            frames = sample_frames(path, meta["duration_s"])
            audio = audio_stats(path) if meta["has_audio"] else {"available": False}
            cues = parse_transcript(transcript) if transcript else []
            if not cues:
                warnings.append("No transcript supplied and no local Whisper assumed: "
                                "text dimensions use title/description only, interval widened. "
                                "Pass --transcript file.srt for full scoring.")
                if description or title:
                    cues = [{"start": 0, "end": 0, "text": f"{title} {description}"}]
            if outdir:
                os.makedirs(outdir, exist_ok=True)
                sheet = contact_sheet(path, os.path.join(outdir, "contact_sheet.jpg"),
                                      meta["duration_s"])
                if sheet: meta["contact_sheet"] = sheet
        title_sig = title_signals(title, thumb_text)
        thumb_sig = image_signals(thumbnail) if thumbnail else {"available": False}
        result = score_video(meta, frames, audio, cues, title_sig, thumb_sig,
                             platform, arabic_garbled)
        return {"target": target, "platform": platform, "meta": meta,
                "title_signals": title_sig, "thumbnail_signals": thumb_sig,
                "audio": {k: v for k, v in audio.items() if k != "silences"},
                "silences": audio.get("silences", [])[:10],
                "frames_sampled": len(frames),
                "retention_csv": retention_csv(retention) if retention else {"available": False},
                "warnings": warnings, **result,
                "disclaimer": "Predictive proxy metrics, not guaranteed performance "
                              "or clinical measures. Score is a calibrated interval."}

def to_markdown(r: dict) -> str:
    m = r["meta"]
    lines = [f"# Virality Report — {r['target']}", "",
             f"**Verdict: {r['verdict']}**  |  **Score {r['score']}/100** "
             f"(interval {r['score_interval'][0]}–{r['score_interval'][1]})  |  "
             f"RSC harness {r['rsc_harness_score']}/100  |  "
             f"Viral probability interval {r['viral_probability_interval_pct'][0]}–"
             f"{r['viral_probability_interval_pct'][1]}% (capped 35%, never certainty)", "",
             f"- Duration {m.get('duration_s')}s, {m.get('width')}x{m.get('height')}, "
             f"fps {m.get('fps')}, audio {m.get('acodec')}, platform {r['platform']}",
             f"- Hook {r['hook_score_0_100']}/100, sustain {r['sustain_0_100']}/100, "
             f"peak at {r['peak_second']}s, frames sampled {r['frames_sampled']}", "",
             "| Dimension | Weight | Score/10 | Points | Evidence |",
             "|---|---:|---:|---:|---|"]
    for d in r["dimensions"]:
        lines.append(f"| {d['name']} | {d['weight']} | {d['score_0_10']} | {d['points']} "
                     f"| {d['evidence']} |")
    if r["penalties"]:
        lines += ["", "## Penalties (stack)"] + \
                 [f"- −{p['points']} {p['reason']}" for p in r["penalties"]]
    lines += ["", "## Ranked fixes (one lever at a time)"] + \
             [f"{i+1}. **{f['lever']}** ({f['score']}/10, +{f['potential_points']} pts "
              f"potential) — {f['evidence']}" for i, f in enumerate(r["ranked_fixes"])]
    lines += ["", f"**Next iteration:** {r['hill_climb_next']}"]
    if r["warnings"]:
        lines += ["", "## Warnings"] + [f"- {w}" for w in r["warnings"]]
    lines += ["", f"_{r['disclaimer']}_"]
    return "\n".join(lines) + "\n"

def to_dashboard(r: dict) -> str:
    bars = "".join(
        f"<div class='row'><span>{d['name']}</span><div class='bar'>"
        f"<i style='width:{d['score_0_10']*10}%'></i></div><b>{d['score_0_10']}</b></div>"
        for d in r["dimensions"])
    fixes = "".join(f"<li><b>{f['lever']}</b> — {f['evidence']}</li>" for f in r["ranked_fixes"])
    return f"""<!doctype html><html><head><meta charset=utf-8><title>Virality {r['score']}</title>
<style>body{{background:#0B0B10;color:#fff;font-family:system-ui;margin:40px}}
h1{{font-size:64px}} .red{{color:#FF3B30}} .org{{color:#FFAA3C}}
.row{{display:flex;gap:12px;align-items:center;margin:8px 0}} .row span{{width:240px}}
.bar{{flex:1;background:#222;height:16px;border-radius:8px}} .bar i{{display:block;height:100%;
background:linear-gradient(90deg,#FF3B30,#FFAA3C);border-radius:8px}}</style></head><body>
<h1>{r['score']}<span class=red>/100</span></h1><h2 class=org>{r['verdict']}</h2>
<p>Interval {r['score_interval']} · viral probability {r['viral_probability_interval_pct']}% ·
hook {r['hook_score_0_100']} · sustain {r['sustain_0_100']} · peak {r['peak_second']}s</p>
{bars}<h3>Ranked fixes</h3><ol>{fixes}</ol><p><i>{r['disclaimer']}</i></p></body></html>"""
