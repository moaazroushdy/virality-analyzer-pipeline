---
name: virality-analyzer-pipeline
description: Score any finished video (or script, before rendering) for virality with one measured pipeline merging five sources — hook/Frame 0, retention architecture, emotion, packaging, platform fit — outputting a 0-100 interval score, PASS/FIX/REJECT verdict, and ranked one-lever fixes. Use as Stage-0/post-render gate before publishing any Short/Reel/TikTok/ad, and for variant tournaments.
---

# Virality Analyzer Pipeline

One pipeline, five sources merged (coverage: `docs/COVERAGE.md`).
Stdlib Python + ffmpeg/ffprobe. No API keys, no uploads, runs locally.

## Run it

```bash
# finished video (full gate)
python3 -m virality analyze video.mp4 --title "Your Title Here?" \
  --thumbnail thumb.png --thumb-text "HOOK WORDS" --platform shorts \
  --transcript captions.srt --out report/

# script BEFORE rendering (cheapest gate — kill weak ideas for seconds, not hours)
python3 -m virality analyze --script script.txt --title "..." --platform shorts

# variant tournament (ranked, hook breaks ties)
python3 -m virality analyze a.mp4 b.mp4 c.mp4 --title "..."

# real retention data from YouTube Studio export
python3 -m virality analyze video.mp4 --retention-csv retention.csv
```

Exit code is the gate: `0` pass (≥75), `2` fix (60–74), `3` reject (<60).

## Agent workflow

1. **Score before rendering** when a script/transcript exists; score the
   finished file again as the pre-publish gate. Never skip the second run.
2. Read the contact sheet (`--out` writes it) with your own eyes: Frame 0
   must read muted in ≤1s (topic + stakes + open question). The machine
   score does not replace this cold read.
3. Judge `originality_context` yourself from the sheet (proxy default 6/10)
   and say so; do not silently accept it.
4. Apply gates exactly: **≥75 publish, 60–74 fix ONE named lever and
   re-score once, <60 reject/redesign. Garbled Arabic voice/text = veto**
   (`--arabic-garbled`) at any score.
5. Fixes are bounded hill-climbing: change only the top lever, re-score,
   keep only if the gain beats noise (~3 pts) and no hard gate regresses.
   Max 2 rounds/stage, 3 final-whole. Log predicted vs actual outcome.
6. Report the interval, never a point promise: "74 (68–80), viral
   probability 12–20%" — capped at 35%, calibrated, not certainty.
7. Adjacent jobs route to the vendored skills: topic demand →
   `vendor/reel-runbook/skills/topics`, hook writing →
   `vendor/reel-runbook/skills/hooks`, title/chapters/SEO/comments/audit →
   `vendor/youtube-agent-skill/skills/*`, Higgsfield predictor (if the
   connector exists) → `vendor/mergedmedia-virality-analyzer`.

## Hard rules

- Score the clip's execution, not the topic's interest.
- Weights are frozen; argue in the reasons, never retune per video.
- Every low dimension needs timestamped evidence, not a generality.
- No transcript = wider interval, stated plainly; never invent dialogue.
- Predictive proxy metrics, not guaranteed performance or clinical measures.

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
