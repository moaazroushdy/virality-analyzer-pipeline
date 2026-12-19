"""
virality-gate — local dashboard renderer.

Reads a Higgsfield virality_predictor job_display JSON output, generates
an ALVA-branded local HTML dashboard with a "WHY" infographic layer,
spawns a detached localhost http server, and opens it in the default
browser.

Usage:
    python render.py <job_display_json_path> [video_filename]

The JSON can be either:
  - The raw `job_display` response (with `results` array)
  - A single result item (already extracted)
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import uuid
import webbrowser
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
TEMPLATE_PATH = SCRIPT_DIR / "template.html"


def find_free_port() -> int:
    s = socket.socket()
    s.bind(("", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def color_class(score: float, low: int = 50, high: int = 70) -> str:
    if score >= high:
        return "green"
    if score >= low:
        return "yellow"
    return "red"


def compute_verdict(scores: dict, duration: float) -> tuple[str, str, str]:
    hook = scores["hook_score"]
    vp = scores["viral_potential"]
    sustain = scores["sustain"]
    peak = scores["peak_second"]
    peak_too_late = peak > duration * 0.5

    if vp >= 70 and hook >= 60 and not peak_too_late:
        return ("PASS", "pass", "Post it. Hook works, virality above threshold, peak hits early.")
    if vp >= 55 and hook >= 50 and not peak_too_late:
        return ("MARGINAL", "marginal", "Acceptable. Post if no time for a re-cut; expect modest reach.")
    if hook < 50 and sustain >= 70:
        return (
            "RECUT HOOK",
            "recut",
            "Body works, hook doesn't. Replace the first 1–2 seconds with a sharper visual hit, keep the rest, re-score before posting.",
        )
    if vp < 55 and sustain < 70:
        return ("KILL", "kill", "Concept didn't land. Don't post — rework the script before re-shooting.")
    return ("REVIEW", "review", "Mixed signals — review the dashboard manually before deciding.")


def hook_why(score: int) -> str:
    if score < 30:
        return "Critical fail. Viewer didn't lock in. IG decides reach in this window — distribution will be capped."
    if score < 50:
        return "Weak. First 3 seconds don't grab. IG likely suppresses reach."
    if score < 70:
        return "Mediocre. Functional but not standout. Reach will be average."
    return "Strong. Algorithm-friendly opening — viewers lock in early."


def overall_why(score: int) -> str:
    if score >= 70:
        return "Above the virality threshold."
    if score >= 50:
        return "Median creative — won't pop, won't tank."
    return "Below threshold. Reach will be capped by the algo."


def engagement_why(score: int) -> str:
    if score >= 70:
        return "High brain engagement — viewers attentive throughout."
    if score >= 50:
        return "Moderate engagement. Some attention drift."
    return "Low engagement — viewer minds wander."


def sustain_why(score: int) -> str:
    if score >= 80:
        return "Holds attention. Once captured, viewers watch through."
    if score >= 50:
        return "Decent retention through the cut."
    return "Loses viewers mid-way. Mid-roll drop-off problem."


def peak_why(peak_sec: int, duration: float) -> str:
    pct = peak_sec / max(duration, 1)
    if pct < 0.3:
        return f"Peak hit at {pct:.0%} mark — algorithm-friendly. Engagement spikes early."
    if pct < 0.6:
        return f"Peak at {pct:.0%} — standard pacing."
    return f"Peak at {pct:.0%} — too late. IG's reach decision lands before the peak hits."


def generate_why_points(analysis: dict, duration: float) -> list[tuple[str, str, str]]:
    """Return list of (type, title, detail) tuples — type in {win, fail, neutral}."""
    scores = analysis["scores"]
    regions = {r["id"]: r for r in analysis["regions"]}
    points: list[tuple[str, str, str]] = []

    # Hook
    if scores["hook_score"] < 40:
        points.append((
            "fail",
            "Weak hook",
            f"Hook scored {scores['hook_score']}/100 (0–3s window). "
            "The first 3 seconds didn't grab the viewer — and IG's algorithm decides reach based on this exact window.",
        ))
    elif scores["hook_score"] >= 60:
        points.append((
            "win",
            "Strong hook",
            f"Hook scored {scores['hook_score']}/100. Viewers lock in fast — algorithm-friendly opening.",
        ))

    # Sustain
    if scores["sustain"] >= 80:
        points.append((
            "win",
            "Holds attention all the way through",
            f"Sustain {scores['sustain']}/100 — once captured, viewers watch the full cut without dropping off.",
        ))
    elif scores["sustain"] < 50:
        points.append((
            "fail",
            "Loses viewers mid-way",
            f"Sustain {scores['sustain']}/100. Even captured viewers drop off before the end.",
        ))

    # Peak timing
    peak_pct = scores["peak_second"] / max(duration, 1)
    if peak_pct > 0.7:
        points.append((
            "fail",
            "Engagement peaks too late",
            f"Engagement hit its peak at second {scores['peak_second']} of {int(duration)} ({peak_pct:.0%} into the video). "
            "IG decides reach in the first 6 seconds — peaks after that don't drive distribution.",
        ))
    elif peak_pct < 0.3:
        points.append((
            "win",
            "Early engagement peak",
            f"Engagement peaked at second {scores['peak_second']} ({peak_pct:.0%} in). Hits hard, fast — algorithm-friendly.",
        ))

    # DMN
    dmn = regions.get("default_mode")
    if dmn:
        vals = dmn["values_by_frame"]
        if len(vals) >= 4:
            half = len(vals) // 2
            first_avg = sum(vals[:half]) / half
            last_avg = sum(vals[half:]) / (len(vals) - half)
            drop = first_avg - last_avg
            if drop > 0.15:
                points.append((
                    "win",
                    "Mind-wandering crashes",
                    f"Default Mode Network dropped {first_avg:.2f} → {last_avg:.2f}. Viewer locked in — mind stops wandering once captured.",
                ))
            elif drop < 0.05:
                points.append((
                    "fail",
                    "Viewer never locks in",
                    f"DMN stayed high ({first_avg:.2f} → {last_avg:.2f}) — mind wandered through the whole video. The content never captured the viewer.",
                ))

    # Visual cortex slow build
    visual = regions.get("visual_occipital")
    if visual:
        vals = visual["values_by_frame"]
        if len(vals) >= 3:
            first = vals[0]
            peak = max(vals)
            peak_idx = vals.index(peak)
            if peak > first + 0.1 and peak_idx > len(vals) * 0.5:
                points.append((
                    "fail",
                    "Visual interest builds slowly",
                    f"Visual cortex climbed from {first:.2f} to {peak:.2f}, peaking at second {peak_idx}. "
                    "Slow visual reveal — Reels rewards visual hits in the first 1–2 seconds, not slow burns.",
                ))

    # Frontoparietal attention drop
    fp = regions.get("frontoparietal_attention")
    if fp:
        vals = fp["values_by_frame"]
        if len(vals) >= 3:
            mid_idx = len(vals) // 2
            first = vals[0]
            mid = vals[mid_idx]
            if first > 0.45 and mid < first - 0.1:
                points.append((
                    "neutral",
                    "Attention dipped at midpoint",
                    f"Frontoparietal attention spiked at second 0 ({first:.2f}) but dropped to {mid:.2f} mid-roll. "
                    "Hook captured, then lost momentum before recovering.",
                ))

    if not points:
        points.append((
            "neutral",
            "Mixed signals",
            "No metric strongly wins or fails. Review the full dashboard manually before deciding.",
        ))

    return points


def render_template(template: str, data: dict) -> str:
    out = template
    for key, val in data.items():
        out = out.replace(f"__{key}__", str(val))
    return out


def color_hex_for_score(score: float, low: int = 50, high: int = 70) -> str:
    if score >= high:
        return "oklch(72% 0.22 155)"
    if score >= low:
        return "oklch(78% 0.18 85)"
    return "oklch(65% 0.25 25)"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python render.py <json_file> [video_filename]", file=sys.stderr)
        return 1

    json_path = Path(sys.argv[1])
    video_filename = sys.argv[2] if len(sys.argv) > 2 else "video.mp4"

    if not json_path.exists():
        print(f"JSON file not found: {json_path}", file=sys.stderr)
        return 1

    with open(json_path, encoding="utf-8") as f:
        result = json.load(f)

    # Unwrap if it's a job_display response
    if "results" in result and isinstance(result["results"], list) and result["results"]:
        result = result["results"][0]

    analysis = result["params"]["analysis"]
    scores = analysis["scores"]
    duration = analysis["timeline"]["duration_seconds"]
    hf_dashboard_url = result.get("results", {}).get("rawUrl", "")
    job_id = result.get("id", uuid.uuid4().hex)

    verdict_text, verdict_class, verdict_action = compute_verdict(scores, duration)
    why_points = generate_why_points(analysis, duration)

    # Why headline
    win_count = sum(1 for p in why_points if p[0] == "win")
    fail_count = sum(1 for p in why_points if p[0] == "fail")
    if fail_count > win_count:
        why_headline = "doesn't work"
    elif win_count > fail_count:
        why_headline = "works"
    else:
        why_headline = "performs the way it does"

    # Why points HTML
    why_html_parts = []
    for wp_type, wp_title, wp_detail in why_points:
        why_html_parts.append(
            f'<li class="why-point {wp_type}">'
            f'<div>'
            f'<div class="why-point-title">{wp_title}</div>'
            f'<div class="why-point-detail">{wp_detail}</div>'
            f"</div></li>"
        )
    why_html = "\n".join(why_html_parts)

    # Brain regions HTML
    region_html_parts = []
    for r in analysis["regions"]:
        if r["id"] == "default_mode":
            display_val = 1 - r["mean_score"]
            interp_suffix = " (inverted — lower DMN = more focus)"
        else:
            display_val = r["mean_score"]
            interp_suffix = ""
        pct = display_val * 100
        bar_color = color_hex_for_score(pct, 40, 55)
        region_html_parts.append(
            f'<div class="region">'
            f'<div>'
            f'<div class="region-title">{r["title"]}</div>'
            f'<div class="region-subtitle">{r["subtitle"]}{interp_suffix}</div>'
            f"</div>"
            f'<div class="region-bar">'
            f'<div class="region-bar-fill" style="--w:{pct:.0f}%;background:{bar_color}"></div>'
            f"</div>"
            f'<div class="region-value">{display_val:.2f}</div>'
            f"</div>"
        )
    regions_html = "\n".join(region_html_parts)

    # Probability ring
    probability_offset = 552.92 * (1 - scores["viral_potential"] / 100)

    # Bar colors per metric (sustain uses 50/80 thresholds)
    hook_color = color_class(scores["hook_score"])
    overall_color = color_class(scores["overall_score"])
    eng_color = color_class(scores["brain_engagement"])
    sustain_color = color_class(scores["sustain"], 50, 80)
    peak_pct = (scores["peak_second"] / max(duration, 1)) * 100
    if peak_pct < 30:
        peak_color = "green"
    elif peak_pct < 60:
        peak_color = "yellow"
    else:
        peak_color = "red"

    # Recommendation
    if verdict_class == "pass":
        recommendation = (
            "Ship it. The hook works, sustain is solid, and engagement peaks in the algorithm-friendly window. "
            "Schedule the post and write the caption."
        )
    elif verdict_class == "marginal":
        recommendation = (
            "Post it if you're out of time, but consider a re-cut if this is a flagship piece. "
            "Expected reach is modest — don't pin hopes on this going viral."
        )
    elif verdict_class == "recut":
        recommendation = (
            f"Don't post yet. Replace the first 1–2 seconds with a sharper visual hit. "
            f"The body holds attention (sustain {scores['sustain']}/100) — the hook is the only bottleneck. "
            "One re-cut, re-score, ship."
        )
    elif verdict_class == "kill":
        recommendation = (
            "Don't post this version. Hook is weak AND sustain is weak — the concept itself isn't connecting. "
            "Rework the script before re-shooting."
        )
    else:
        recommendation = (
            "Mixed signals — review the metrics and brain region activity manually before deciding."
        )

    # Timeline data
    timeline_json = json.dumps({
        "labels": analysis["timeline"]["time_seconds"],
        "global": analysis["global_scores_by_frame"],
    })

    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    data = {
        "FILENAME": video_filename,
        "DURATION": int(duration),
        "VERDICT": verdict_text,
        "VERDICT_CLASS": verdict_class,
        "VERDICT_ACTION": verdict_action,
        "PROBABILITY_OFFSET": f"{probability_offset:.2f}",
        "VIRAL_POTENTIAL": scores["viral_potential"],
        "HOOK_SCORE": scores["hook_score"],
        "HOOK_COLOR": hook_color,
        "HOOK_WHY": hook_why(scores["hook_score"]),
        "OVERALL_SCORE": scores["overall_score"],
        "OVERALL_COLOR": overall_color,
        "OVERALL_WHY": overall_why(scores["overall_score"]),
        "BRAIN_ENGAGEMENT": scores["brain_engagement"],
        "ENG_COLOR": eng_color,
        "ENG_WHY": engagement_why(scores["brain_engagement"]),
        "SUSTAIN": scores["sustain"],
        "SUSTAIN_COLOR": sustain_color,
        "SUSTAIN_WHY": sustain_why(scores["sustain"]),
        "PEAK_SECOND": scores["peak_second"],
        "PEAK_PCT": f"{peak_pct:.0f}",
        "PEAK_COLOR": peak_color,
        "PEAK_WHY": peak_why(scores["peak_second"], duration),
        "WHY_HEADLINE": why_headline,
        "WHY_POINTS": why_html,
        "BRAIN_REGIONS": regions_html,
        "TIMELINE_DATA": timeline_json,
        "DISCLAIMER": analysis["score_details"]["disclaimer"],
        "HF_DASHBOARD_URL": hf_dashboard_url,
        "RECOMMENDATION": recommendation,
    }

    html = render_template(template, data)

    # Write to temp dir
    tmpdir = Path(tempfile.gettempdir()) / f"virality-gate-{job_id[:8]}"
    tmpdir.mkdir(parents=True, exist_ok=True)
    out_html = tmpdir / "index.html"
    out_html.write_text(html, encoding="utf-8")

    # Spawn detached background server
    port = find_free_port()
    if sys.platform == "win32":
        DETACHED_PROCESS = 0x00000008
        CREATE_NO_WINDOW = 0x08000000
        flags = DETACHED_PROCESS | CREATE_NO_WINDOW
        subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
            cwd=str(tmpdir),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
            close_fds=True,
        )
    else:
        subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
            cwd=str(tmpdir),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    time.sleep(0.6)
    url = f"http://127.0.0.1:{port}/"
    webbrowser.open(url)

    print(f"Dashboard: {url}")
    print(f"Files: {tmpdir}")
    print(f"Verdict: {verdict_text} ({scores['viral_potential']}% viral potential)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
