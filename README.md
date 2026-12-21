<div align="center">

![Virality Analyzer Pipeline](assets/hero.png)

# 🔥 Virality Analyzer Pipeline

**Five virality systems merged into ONE pipeline that really analyzes your videos.**
Hook · Retention · Emotion · Packaging · Platform — measured from the actual file, not vibes.

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Deps](https://img.shields.io/badge/deps-stdlib%20%2B%20ffmpeg-brightgreen) ![Tests](https://img.shields.io/badge/tests-9%20passing-brightgreen) ![License](https://img.shields.io/badge/license-MIT-orange) ![Gate](https://img.shields.io/badge/gate-75%2B%20publish-red)

![Pipeline](assets/pipeline.svg)

</div>

## ⚡ Quickstart

```bash
git clone https://github.com/moaazroushdy/virality-analyzer-pipeline
cd virality-analyzer-pipeline

# 1) Score a finished video (the pre-publish gate)
python3 -m virality analyze my-short.mp4 \
  --title "Why Fear Wins Every Time?" \
  --thumbnail thumb.png --thumb-text "HE LOST?!" \
  --platform shorts --transcript captions.srt --out report/

# 2) Score the SCRIPT before rendering (kill weak ideas in seconds)
python3 -m virality analyze --script script.txt --title "..." --platform shorts

# 3) Variant tournament — ranked, hook breaks ties
python3 -m virality analyze a.mp4 b.mp4 c.mp4 --title "..."

# 4) Feed real YouTube Studio retention data back in
python3 -m virality analyze my-short.mp4 --retention-csv retention.csv
```

**Exit code = the gate:** `0` publish (≥75) · `2` fix one lever (60–74) · `3` reject (<60).
Outputs: terminal report + `report.md` + `report.json` + cinematic `dashboard.html` + contact sheet.

> Requirements: Python 3.10+ and `ffmpeg`/`ffprobe` on PATH. No pip installs, no API keys,
> no uploads — your video never leaves your machine. URL input works if `yt-dlp` is present.

## 🧠 What it measures

| Stage | What happens | Merged from |
|---|---|---|
| **1 Ingest** | ffprobe: duration, resolution, fps, codecs, aspect | all five |
| **2 Frames** | 2 fps sampling: brightness, contrast, color, black-frame, visual change; contact sheet | reel-runbook, ad-analyzer |
| **3 Audio** | loudness (mean/max dB), silence map, longest dead air | reel-runbook, youtube-agent |
| **4 Text** | transcript/script: hook words, emotion lexicon (EN+AR), fillers, questions, words/sec | youtube-agent, rsc-harness |
| **5 Packaging** | title length/curiosity/numbers, thumbnail contrast, title↔thumb duplication | youtube-agent, owner rules |
| **6 Retention** | visual resets, dead zones, sustain proxy, peak second; real Studio CSV drops | ad-analyzer, mergedmedia, youtube-agent |
| **7 Score** | 11 weighted dimensions + stacking penalties + frozen RSC harness sub-score | rsc-harness + all |
| **8 Verdict** | PASS / FIX / REJECT (+RECUT HOOK flag), interval, ranked one-lever fixes | mergedmedia + owner gates |

```mermaid
flowchart LR
    A[Video / URL / Script] --> B[Probe + Frames + Audio]
    B --> C[Hook 0-3s + Frame 0]
    B --> D[Retention architecture]
    B --> E[Emotion + peak + sustain]
    A --> F[Title + thumbnail packaging]
    C & D & E & F --> G[11-dimension scorecard]
    G --> H{Gate}
    H -->|75+| I[🚀 Publish]
    H -->|60-74| J[🔧 Fix ONE lever, re-score]
    H -->|<60| K[🛑 Reject / redesign]
    J --> G
```

## 🎯 The scorecard (weights frozen — the instrument does not bend per video)

| Dimension | Weight | Dimension | Weight |
|---|---:|---|---:|
| Hook 0–3s | 15 | Shareability | 10 |
| Retention architecture | 15 | Comment-worthiness | 5 |
| First frame | 10 | Packaging (title+thumbnail) | 10 |
| Emotion / arousal | 10 | Pacing & sound | 5 |
| Story clarity & density | 10 | Platform fit | 5 |
| Originality & context | 5 | **Total** | **100** |

Plus the **RSC harness sub-score** (fixed 10 criteria: hook 20, retention 20, emotion 15,
share 10, comments 10, clarity/density/originality/context/story 5 each) and **stacking
penalties** (weak hook −10, no emotion −10, dead zone −5, late peak −5, filler opening −5…).

<div align="center">

![Gauge](assets/gauge.svg)

</div>

**Honesty contract:** the score is a *calibrated interval*, and viral probability is reported
as a range **capped at 35%** — never certainty. Garbled Arabic voice/text is a **hard veto**
at any score. *Predictive proxy metrics, not guaranteed performance or clinical measures.*

## 📊 Real example (owner's published film)

`examples/youssef-healing-film/` — a real 50s Arabic healing film, analyzed end-to-end:

> **Score 74.4/100 (interval 68.4–80.4) · RSC harness 77.2 · Hook 90/100 · Sustain 98.7**
> Verdict: **FIX — one named lever.** Top fixes: shareability trigger, thumbnail contrast,
> transcript-backed story density. (The owner's own pre-publish system had scored this film
> 76/100 — the merged pipeline lands within noise of it, from the file alone.)

## 🔀 The merge — 100% accounted for

| Source | Files inspected | License | Treatment |
|---|---:|---|---|
| [Ochakov64/ad-virality-analyzer](https://github.com/Ochakov64/ad-virality-analyzer) | 18/18 | none | essence reimplemented (emotion/peak/retention proxies) |
| [opus-pro/reel-runbook](https://github.com/opus-pro/reel-runbook) | 121/121 | MIT | **vendored in full** + rubrics merged |
| [utillayer/youtube-agent-skill](https://github.com/utillayer/youtube-agent-skill) | 38/38 | MIT | **vendored in full** + tools merged |
| [rsc-harness-viral-score](https://skills-hub.ai/skills/rsc-harness-viral-score) | full rubric | unclear | fixed harness reimplemented |
| [mergedmediateam/virality-analyzer](https://github.com/mergedmediateam/virality-analyzer) | 6/6 | MIT | **vendored in full** + verdict/dashboard merged |

Every capability of every source is mapped to a stage, vendored, reimplemented, or
explicitly excluded with a reason in **[docs/COVERAGE.md](docs/COVERAGE.md)** — nothing
silently dropped. Excluded on purpose: TRIBE v2 brain plots (GPU model weights) and the
Higgsfield cloud predictor (paid external API) — both replaced by local proxies, labelled as such.

## 🤖 Use it as an agent skill

[`SKILL.md`](SKILL.md) wires this as a Stage-0 / post-render gate for AI agents:
score the script before rendering, score the file before publishing, fix one lever at a
time (bounded hill-climbing), log predicted vs actual, recalibrate after 5+ known outcomes.

## 🧪 Tests

```bash
python3 -m unittest discover -s tests   # 9 tests: signals, SRT/CSV parsing, script gate, veto, CLI
```

## 🇪🇬 بالعربي

ده نظام واحد بيحلّل أي فيديو قبل ما تنشره: بيقيس الهوك في أول 3 ثواني، أول فريم،
إيقاع التغيير البصري والمناطق الميتة، المشاعر، العنوان والصورة المصغرة، وملاءمة
المنصة (Shorts/TikTok/Reels)، ويديك درجة من 100 **كمدى مش رقم مضمون**، وحكم واضح:
**75+ انشر، 60–74 صلّح حاجة واحدة وأعد القياس، أقل من 60 ارفض وأعد التصميم**.
العربي المشوّه (صوت أو نص) = رفض فوري مهما كانت الدرجة. تقدر تحلّل السكريبت قبل
الرندر، وتقارن نسخ مختلفة في بطولة، وتغذّيه ببيانات الاحتفاظ الحقيقية من يوتيوب ستوديو.
كل ده محليًا على جهازك، من غير مفاتيح API ولا رفع ملفات.

## 📜 License & attribution

Pipeline code: MIT (see [LICENSE](LICENSE)). Vendored MIT sources keep their original
licenses and copyrights under `vendor/*/LICENSE`. The two sources without a clear license
were **not copied** — their methods were reimplemented in original code with citation in
[docs/COVERAGE.md](docs/COVERAGE.md).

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

<!-- text-placement-reel-2026-12-21 -->
## Text Placement — أماكن الكتابة (owner order 2026-12-21, reel عبدالرحمن خالد)
Mandatory at plan + QC via `skills/platform-text-safe-zones/SKILL.md` (all video repos EXCEPT explainer;
reel gave positions qualitatively, pixels = measured MASTER 1080x1920):
- TEXT HOOK at TOP: pill/banner x140-760, y300-420; 2-line hook may extend
  to y560 only if pill zone insufficient — declare which; never below eye line.
- EYE-LINE LOCK: eyes y≈640 (band y600-700, face y560-900), eye y within
  ±20px across cuts AND zoom/punch-in; zoom scales around the eye line.
- CAPTIONS lower-middle: x140-760, y990-1240, word-by-word synced.
- GREEN SAFE ZONE: MASTER x120-888, y288-1248 (below y840 x120-780).
- RED ERROR ZONE = HARD VETO / QC hard fail: top y<288, bottom y1248-1920,
  right rail x780-1080 below y840 — no text, no eyes/face-critical, no
  product-critical content there under any circumstances.
Source: https://www.facebook.com/reel/1546305397326050/ (2026-12-14 as shown).
