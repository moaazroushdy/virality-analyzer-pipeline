---
name: virality-analyzer
description: Score a finished video for virality potential using Higgsfield's `virality_predictor` MCP tool, then render a local cinematic infographic dashboard (verdict / WHY-layer bullets / engagement curve / 5-region cortical breakdown) that opens automatically in the browser. TRIGGER when the user says "score this video", "is this viral", "how viral is X", "check virality", "virality score", "rate this reel", "predict virality", "should I post this" — OR auto-fire as the final pre-publish gate at the end of any reel-production workflow once a final video exists. Auto-handles external files (uploads to Higgsfield) and videos longer than 16 seconds (auto-trims first 15.5s with ffmpeg re-encode, since predictor caps at 16s). Do NOT use for: idea-stage / script-only inputs (predictor needs an actual video), still images.
---

# Virality Analyzer

Pre-publish virality scoring for AI-generated videos. Wraps Higgsfield's `virality_predictor` MCP tool (internal model: `brain_activity` — fsaverage cortical-mesh proxy, NOT actual neuroscience) and renders a custom infographic dashboard with a plain-English "why this works / doesn't work" layer.

**Disclaimer Higgsfield ships with every result, repeat to user verbatim once per session:** *"Predictive proxy metrics, not guaranteed performance or clinical measures."*

---

## When to fire

**Auto-fire WITHOUT asking** when:
- User says "score this video" / "is this viral?" / "how viral is X?" / "check virality" / "rate this reel" / "predict virality" / "should I post this?"
- `viral-reel-pipeline` finishes producing a final video → score before user publishes
- User pastes a Higgsfield generation URL or media_id with any virality-adjacent question

**Do NOT fire** when:
- User has only an idea / script / concept (no video yet) — predictor needs an actual video. Suggest generating first via `viral-reel-pipeline`.
- Still images — video-only.

**Auto-handle, don't refuse**:
- Videos from CapCut / DaVinci / external source — auto-upload via `media_upload` + `media_confirm`, then score the resulting media_id.
- Videos > 16 seconds — predictor caps at 16s. Auto-trim first 15.5s with ffmpeg re-encode (the hook is what matters most for virality anyway), upload the trimmed file, score that. Mention the trim explicitly in the report.

---

## Workflow — follow exactly

### Step 1 — identify the input
Need a Higgsfield `media_id` (uploaded video) OR `job_id` (completed video generation). Both are UUIDs.
- If user pasted a generation URL like `hf_20260507_183058_fa1c5b57-d951-42d0-876b-9a459241386f.mp4`, the trailing UUID *is* the `job_id`.
- If user gave nothing specific ("score my last reel"), call `mcp__...__show_generations({type: "video", size: 10})` and pick the most recent OR ask if multiple are recent.
- **If the user points at an external file (Drive / local path / Z: drive)** — Glob to find it, then jump to Step 1.5 (upload).

### Step 1.5 — pre-flight (only if input is an external file)
1. Get duration: `ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "<path>"`
2. **If duration > 16s**: trim with re-encode (stream copy ends at next keyframe and overshoots). Run:
   `ffmpeg -y -ss 0 -i "<path>" -t 15.5 -c:v libx264 -preset veryfast -crf 20 -c:a aac -b:a 192k "<temp_dir>/<name>_hook155.mp4"`
   (The 15.5s target gives margin under the 16.0s API cap.)
3. Get presigned upload URL: `mcp__...__media_upload({filename, content_type: "video/mp4"})`
4. PUT the bytes via curl: `curl -X PUT -H "Content-Type: video/mp4" --data-binary "@<path>" "<presigned_url>" -w "HTTP %{http_code} | %{size_upload} bytes | %{time_total}s\n" -s -o NUL`
5. Confirm: `mcp__...__media_confirm({media_id, type: "video"})`
6. Use the resulting `media_id` in Step 2.

### Step 2 — fire the predictor (action="create")
```
mcp__...__virality_predictor({
  action: "create",
  params: {
    model: "virality_predictor",
    medias: [{ role: "video", id: "<UUID>" }]
  }
})
```
Returns `{ job_id, model, poll_interval }`. Save the `job_id` for polling.

### Step 3 — poll until completed
Wait ~20s, then call `mcp__...__job_display({ ids: ["<job_id>"] })`. Check `results[0].status`:
- `in_progress` → wait another 10–15s, re-poll. Cap at 3 polls (~60s total) before erroring out.
- `completed` → proceed.

### Step 4 — extract scores
From `results[0].params.analysis.scores`:
- `hook_score` (0–100, measured on `hook_window_seconds: [0, 3]`)
- `viral_potential` (0–100)
- `overall_score` (0–100)
- `brain_engagement` (0–100)
- `sustain` (0–100, higher = engagement holds steady)
- `peak_score` (0–1) and `peak_second` (when engagement peaked — earlier = better hook)

From `results[0].params.analysis.regions`, pull all 5:
- `visual_occipital` — visual cortex proxy
- `auditory_temporal` — auditory cortex proxy
- `language_frontotemporal` — language network proxy
- `frontoparietal_attention` — attention network proxy
- `default_mode` — **`lower_better: true`** (DMN = mind-wandering; lower = more engaged). When reporting DMN, INVERT — high DMN value is BAD.

Each region has `values_by_frame[]` — useful to call out *when* a region peaks/crashes.

### Step 5 — compute verdict (use these thresholds)

| Condition | Verdict | Action |
|---|---|---|
| `viral_potential` ≥ 70 AND `hook_score` ≥ 60 | **PASS** | Post it. |
| `viral_potential` 55–69 AND `hook_score` ≥ 50 | **MARGINAL** | Acceptable. Post if no time to re-cut; expect modest reach. |
| `hook_score` < 50 AND `sustain` ≥ 70 | **RECUT HOOK** | Body works, hook doesn't. Replace first 1–2s only. |
| `viral_potential` < 55 AND `sustain` < 70 | **KILL** | Concept didn't land. Don't post; rework script. |
| `peak_second` > 50% of video duration | **HOOK FAILS** flag (overrides) | Engagement only kicks in late — re-cut hook regardless of headline scores. |
| DMN does NOT crash before `duration / 2` | **HOOK FAILS** flag (overrides) | Viewer mind-wandered through the hook. Re-cut. |

If multiple verdicts apply, take the MORE conservative one (KILL > RECUT > MARGINAL > PASS).

### Step 6 — render + open the local dashboard
This is the primary visual output (NOT Higgsfield's hosted dashboard — that's linked from the local one as a fallback for the 3D brain mesh).

1. Save the full `job_display` response to a temp file. Use the OS temp dir:
   - Windows: `%TEMP%\virality_<job_id_short>.json`
   - macOS/Linux: `/tmp/virality_<job_id_short>.json`
2. Run the renderer (path resolves against the auto-injected "Base directory for this skill" shown at skill load):
   ```
   python "<skill-base>/dashboard/render.py" "<json_path>" "<original_filename>"
   ```
   Example on Windows: `python "C:/Users/<you>/.claude/skills/virality-analyzer/dashboard/render.py" ...`
   Example on macOS/Linux: `python3 "$HOME/.claude/skills/virality-analyzer/dashboard/render.py" ...`
3. The renderer:
   - Computes verdict + WHY-layer bullets from the scores + brain regions
   - Generates dark-cinematic HTML (OKLCH palette, Inter variable, JetBrains Mono for figures)
   - Spawns a detached `python -m http.server` on a free port (Windows: `DETACHED_PROCESS | CREATE_NO_WINDOW` flags; Unix: `start_new_session=True`) so it survives the Claude session
   - Opens `http://127.0.0.1:<port>/` in the default browser
   - Prints `Dashboard: <url>` + `Verdict: <text>` to stdout
4. Surface the URL + verdict to the user.

DO NOT skip this — the visual infographic IS the deliverable. Higgsfield's hosted dashboard is a fallback link inside the local one.

### Step 7 — report to user

Use this format exactly:

```
**Verdict: <PASS / MARGINAL / RECUT HOOK / KILL>**

| Metric | Score | Read |
|---|---|---|
| Hook (0–3s) | XX/100 | <interpretation> |
| Viral potential | XX/100 | <interpretation> |
| Overall | XX/100 | <interpretation> |
| Brain engagement | XX/100 | <interpretation> |
| Sustain | XX/100 | <interpretation> |
| Peak | second N of M | <early=good, late=bad> |

**Brain regions** — <one-line callout: which region peaks early, which crashes late, DMN crash timing especially>.

**Action**: <recut hook / post as-is / kill / variant tournament suggestion>.

Dashboard opened in browser — bars + 3D brain mesh.
```

Keep it tight per Alvar's CLAUDE.md (short, direct, no filler).

---

## Variant tournament mode

If user generated 2+ variants of the same idea ("score these 3 hook versions"):
1. Fire `create` on ALL variants in parallel (single message, multiple tool calls).
2. Collect all `job_id`s.
3. Poll all together with `job_display({ ids: [<all_job_ids>] })`.
4. Compare on `hook_score` first (largest delta on Reels), `viral_potential` second, `peak_second` third (earlier = better).
5. Recommend the winner. Open the winner's dashboard only (or all 3 if user asks).

---

## Thresholds calibration

Default thresholds above are heuristics for short-form Reels tuned from Higgsfield's training distribution. **Recalibrate after scoring 5+ of your own reels with known IG/TikTok performance**:
- Score reels that already popped (e.g. 50k+ views).
- Score reels that flopped (<5k views).
- Adjust the table cutoffs in `dashboard/render.py` (`compute_verdict()` function) so the predictor's scores actually predict your real-world outcomes.
- Brand-aware caveat: dark/cinematic/slow-burn content will *always* score lower on hook than punchy stop-scroll content because the model is Reels-tuned. If your audience is landing-page traffic or already-curious viewers, weight `sustain` higher than `hook_score`.

---

## What NOT to do

- Do NOT skip the polling step — the first `job_display` will likely return `in_progress`. Cap at 3 polls (~60s); a 15s/60fps video can take 50+ seconds to analyze.
- Do NOT call `action: "preview"` for the initial scoring — `preview` only re-opens an existing dashboard. Use `create` to start fresh.
- Do NOT report DMN as "high = good." DMN is **`lower_better: true`** in the response. Invert when interpreting.
- Do NOT skip the local renderer step — the ALVA-branded dashboard at `dashboard/render.py` IS the primary deliverable. Higgsfield's hosted dashboard is a fallback link inside it (for the 3D brain mesh).
- Do NOT score raw scripts/ideas — predictor needs an actual video. Tell the user: *"Generate the video first, then score it."*
- Do NOT use `ffmpeg -c copy` for trimming — stream copy ends at the next keyframe, often overshooting the 16s cap. Always re-encode with `-c:v libx264 -t 15.5`.
- Do NOT lie about the methodology — repeat Higgsfield's disclaimer once per session: *"Predictive proxy metrics, not guaranteed performance or clinical measures."*

---

## Cost note

As of 2026-05-09 testing on Higgsfield Creator plan, scoring a single video did NOT visibly debit credits. If Higgsfield starts charging in future, surface the cost to the user before firing on >3 variants.

## Requirements

- **Higgsfield MCP connector** installed and authenticated in Claude Code (Higgsfield Creator plan or higher)
- **Python 3.8+** on PATH (uses `tuple` type hints, pathlib, http.server)
- **ffmpeg + ffprobe** on PATH (needed for the >16s auto-trim path)
- **curl** on PATH (used to PUT bytes to Higgsfield's presigned upload URL — built into Windows 10+, macOS, Linux)
- Network connection at dashboard load time (Inter from Google Fonts CDN, Chart.js from jsdelivr)

## Local dashboard files (DO NOT EDIT inline)

- `dashboard/template.html` — HTML template with placeholder tokens (`__VERDICT__`, `__VIRAL_POTENTIAL__`, `__WHY_POINTS__`, etc.)
- `dashboard/render.py` — Python 3 renderer that takes the `job_display` JSON, computes verdict + WHY bullets, fills the template, spawns detached localhost server, opens browser

If you need to change the visual style, edit `template.html` (CSS in `<style>` block). If you need to change the verdict thresholds or the WHY-layer logic, edit `render.py` (`compute_verdict()` and `generate_why_points()` functions).

The renderer is self-contained — no npm, no build step.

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
