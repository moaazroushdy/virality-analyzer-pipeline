# Virality Analyzer

A free Claude Code skill that scores any Higgsfield-generated video for **virality potential** and renders a cinematic local dashboard explaining *why* it works (or doesn't).

Built on top of Higgsfield's `virality_predictor` MCP tool. When you ask Claude Code "is this viral?" it auto-fires this skill: uploads/trims your video if needed, runs the prediction, computes a verdict (PASS / MARGINAL / RECUT HOOK / KILL), and opens a local infographic in your browser with bars, an engagement curve, a 5-region brain breakdown, and a plain-English "why" layer.

---

## What you see

When the skill fires, your default browser opens to `http://127.0.0.1:<port>/` showing:

- **Verdict** — PASS / MARGINAL / RECUT HOOK / KILL — with a one-line action
- **Viral Potential %** — animated radial gauge (0–100)
- **Why this works / doesn't work** — 3–7 plain-English bullets generated from the data
- **5 metric cards** — Hook (0–3s), Overall, Brain Engagement, Sustain, Engagement Peak — each with a bar and a one-line interpretation
- **Engagement curve** — Chart.js line of normalized engagement across the video's seconds
- **Brain regions** — visual cortex / auditory / language / attention / DMN bars (DMN inverted because lower DMN = more focus)
- **Recommended action** — what to do next ("re-cut first 1–2s", "post it", "kill it")

---

## How to install

You need **Claude Code** installed first ([anthropic.com/claude-code](https://claude.com/product/claude-code)). Then run:

```bash
npx skills add github.com/mergedmediateam/virality-analyzer
```

The Vercel Agent Skills CLI auto-detects Claude Code and installs the skill to `~/.agents/skills/virality-analyzer/`. Restart Claude Code; the skill is now auto-discovered.

**Or install manually** by copying this repo's contents to `~/.claude/skills/virality-analyzer/`:

```bash
git clone https://github.com/mergedmediateam/virality-analyzer ~/.claude/skills/virality-analyzer
```

---

## How to use

In any Claude Code chat, say one of:

- *"Score this video: [Higgsfield URL or media_id]"*
- *"Is this video viral? [path to local mp4]"*
- *"Rate this reel"* (then paste it)
- *"Should I post this?"*

That's it. The skill handles everything: uploading external files to Higgsfield, trimming videos longer than 16 seconds (Higgsfield's API cap), running the prediction, and opening the dashboard.

---

## Requirements

This skill is free, but it depends on tools you must have installed yourself:

| Requirement | Why | Cost |
|---|---|---|
| **Higgsfield MCP connector** | The predictor lives there | Free MCP, but you need a Higgsfield account (Creator plan ≈ free–$10/mo gets you the predictor) |
| **Python 3.8+** | Renderer is Python | Free |
| **ffmpeg + ffprobe** on PATH | Auto-trims videos > 16s with re-encode | Free ([download](https://ffmpeg.org/download.html)) |
| **curl** on PATH | Uploads video bytes to Higgsfield's presigned URL | Built into Windows 10+, macOS, Linux |
| **Network connection** | Inter (Google Fonts) + Chart.js (jsdelivr) load from CDN at dashboard render | Free |

If any of these is missing, the skill will tell you what to install before failing.

---

## How it works under the hood

1. **Identify input.** UUID (Higgsfield media_id or job_id), URL, or local file path.
2. **Pre-flight if external file** — Glob to find it → `ffprobe` for duration → `ffmpeg` re-encode trim if > 16s → `media_upload` (presigned URL) → `curl PUT` → `media_confirm`.
3. **Fire predictor** — `virality_predictor({action: "create", medias: [{role: "video", id}]})`.
4. **Poll** — `job_display({ids})` every 20–25 seconds, capped at 3 polls (~60s).
5. **Extract scores** — `hook_score`, `viral_potential`, `overall_score`, `brain_engagement`, `sustain`, `peak_second` + 5-region cortical breakdown (visual_occipital / auditory_temporal / language_frontotemporal / frontoparietal_attention / default_mode).
6. **Compute verdict** — see thresholds in [`dashboard/render.py`](dashboard/render.py) (`compute_verdict()`).
7. **Render local dashboard** — Python writes a populated HTML to `<temp>/virality-analyzer-<jobid>/index.html`, spawns a detached `python -m http.server` on a free port, opens it in the default browser.

---

## Calibration

Default verdict thresholds are heuristics for short-form Instagram Reels. They will under-rate **slow-burn cinematic** content because the predictor is Reels-tuned (it rewards punchy stop-scroll openings).

After you've scored 5+ of your own videos with known real-world performance, edit the thresholds in [`dashboard/render.py`](dashboard/render.py), inside `compute_verdict()`. The defaults:

```python
viral_potential ≥ 70 AND hook_score ≥ 60        →  PASS
viral_potential 55–69 AND hook_score ≥ 50       →  MARGINAL
hook_score < 50 AND sustain ≥ 70                →  RECUT HOOK
viral_potential < 55 AND sustain < 70           →  KILL
peak_second > duration / 2                      →  HOOK FAILS (override)
DMN does not crash before duration / 2          →  HOOK FAILS (override)
```

---

## Methodology disclaimer

Higgsfield ships this disclaimer with every result, repeated here:

> *"Predictive proxy metrics, not guaranteed performance or clinical measures."*

The internal model (`brain_activity`) simulates 5 cortical regions on the fsaverage FreeSurfer template. It is a proxy for engagement, not a neural recording. Treat the scores as a directional signal, not gospel. The real test is still posting and watching analytics.

---

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, modify it. Attribution appreciated but not required.

---

## Built with

- [Higgsfield](https://higgsfield.ai/) — the prediction model
- [Claude Code](https://claude.com/product/claude-code) — the skill runtime
- [Chart.js](https://www.chartjs.org/) — engagement curve
- [Inter](https://rsms.me/inter/) + [JetBrains Mono](https://www.jetbrains.com/lp/mono/) — typography

<!-- hook-taxonomy-mandatory:v1 -->
## Hooks Mandatory (owner order 2026-12-20)
Every video/output here MUST pass the hook gate
(`skills/hook-taxonomy-mandatory/SKILL.md`, 36 hook types:
anticipation, fake-out, danger, curiosity gap, incomplete list,
process-first, before/after, impossible number, villain, confession,
wrong-answer, countdown, comparison, shock, question, pattern
interrupt, audio/text hooks, and more). No script/render without
declared hook: types, source scene, Frame 0, 0-4 word text, first
line, first sound, open question, stakes, partial/full payoff times.
STORY LAW: open at the MOST EXCITING scene (cold open / in medias
res), withhold its outcome, then rewind/continue and return to that
scene for payoff; never setup/greeting/logo/title/definition first.
Muted 2s: topic+stakes+question. Hill-climb 5-8 hook TYPES -> beam 3
-> blind pairwise; partial payoff ~25%, re-hook 40-60%, full payoff +
callback. Adaptation here: most-exciting-scene cold open for stories; anticipation/fake-out/danger where they fit; wisdom/verdict as payoff. Truth/Arabic veto;
measure VVSA/stayed + APV/completion, predicted vs realised logged.
Evidence: Sam Foundation reel anticipation/fake-out/danger (creator
claim, lead-magnet engagement, not proof); no hook guarantees virality.
