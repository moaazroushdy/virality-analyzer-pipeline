# Coverage Matrix — 100% accounting of the five sources

Inspected 2026-12-19, file-by-file (text files read/indexed; binaries inventoried).
"100% merge" = every capability below is mapped to a pipeline stage, vendored
(MIT sources, full tree under `vendor/`), reimplemented in original code
(no-license / unclear-license sources), or explicitly excluded with a reason.
Nothing was silently dropped.

| # | Source | Files inspected / total | License | Treatment |
|---|---|---:|---|---|
| 1 | [Ochakov64/ad-virality-analyzer](https://github.com/Ochakov64/ad-virality-analyzer) | 18/18 | **None found** | Essence reimplemented; no code/text copied |
| 2 | [opus-pro/reel-runbook](https://github.com/opus-pro/reel-runbook) | 121/121 | MIT | Vendored in full `vendor/reel-runbook/` + methods merged |
| 3 | [utillayer/youtube-agent-skill](https://github.com/utillayer/youtube-agent-skill) | 38/38 | MIT | Vendored in full `vendor/youtube-agent-skill/` + tools merged |
| 4 | [skills-hub rsc-harness-viral-score](https://skills-hub.ai/skills/rsc-harness-viral-score) | 1 page (full rubric) | Unclear (page claims free/open-source, no license text) | Rubric reimplemented as fixed harness; no text copied |
| 5 | [mergedmediateam/virality-analyzer](https://github.com/mergedmediateam/virality-analyzer) | 6/6 | MIT | Vendored in full `vendor/mergedmedia-virality-analyzer/` + verdict/dashboard merged |

## Capability → stage map

### 1. ad-virality-analyzer (TRIBE v2 brain-emotion proxy)
| Capability | Where it lives now |
|---|---|
| Per-second emotion timeline (5 dims: salience, reward, attention, social, empathy) | Stage 2/6 `emotion_arousal` + sustain/peak proxies from frame motion, contrast, color, emotion lexicon — labelled proxy, not neuroscience |
| Virality proxy = peak × social multiplier | Composite score; shareability dimension carries the social multiplier role |
| Hook score 0–3s | `hook_0_3s` dimension + `hook_score_0_100` |
| Retention-weighted score (organic/ad drop-off) | `retention_architecture` + sustain proxy |
| Peak moment timestamp | `peak_second` + late-peak penalty flag |
| Brain surface plots (nilearn/fsaverage) | **Excluded**: needs TRIBE weights + GPU-class deps; replaced by contact sheet + dashboard bars |
| LLM edit suggestions (Claude/Ollama) | Ranked fixes generated deterministically; agent layer (SKILL.md) turns them into edit lines |
| URL download (yt-dlp), image→video, compare runs, Docker | URL input via yt-dlp when present; tournament mode compares variants; Docker excluded (stdlib-only, no need) |
| Example results (McDonald's) | Not copied (no license); our own real example in `examples/` |

### 2. reel-runbook (Topics + Hooks skills)
| Capability | Where it lives now |
|---|---|
| Hooks review rubric: first frame 20, hook 20, story/promise 15, mechanism 10, pacing 10, language 10, ending/loop 10, sound 3, platform 2 | Composite dimensions `first_frame`, `hook_0_3s`, `story_clarity_density`, `retention_architecture`, `pacing_sound`, `platform_fit` (weights rebalanced with other sources, documented in README) |
| Frame analysis script (black/flash/letterbox, contact sheets, transitions, audio, transcript alignment) | Stage 2 frame sampling (brightness/contrast/black/change), contact sheet, silence detection; full original script vendored |
| Readability: fillers, hedges, spoken seconds, rehook gaps | Text signals (filler hits, words/sec, questions); full script vendored |
| Hook families, rehooks at seams, hook packages scored | SKILL.md agent workflow + ranked fixes; references vendored |
| Entertainment score: who cares 15, fresh 10, surprise 15, click 10, share motive 20, arousal 10, depth 10, series 10 | `shareability`, `emotion_arousal`, `packaging`, `originality_context` dimensions; rubric vendored for agent scoring |
| Topic scout (yt-dlp metrics, views÷subs, comment mining, trends/wiki feeds) | Vendored in full; SKILL.md points agents to it for pre-production demand evidence (Stage 0) |
| Calibration logs, evals (planted defects, graders) | Vendored; our interval + recalibration note follows the same discipline |
| README asset generation (Chrome renders) | Excluded from pipeline (docs tooling); vendored as-is |

### 3. youtube-agent-skill (12 skills)
| Capability | Where it lives now |
|---|---|
| yt-script hookscore (specificity/address/stakes/curiosity/brevity) + scriptcheck | Hook text signals + script mode; originals vendored |
| yt-package title linter + thumbnail plan, duplication check | `packaging_title_thumbnail`, title signals, thumb duplication |
| yt-edit dead-air / filler / false-start cut list | Silence detection + filler penalty; deadair.py vendored |
| yt-retention CSV: opening loss, drops, slide | `--retention-csv` stage (biggest drops); retention.py vendored |
| yt-viral swipe ranking vs channel-normal views | Tournament ranking; swipe.py vendored |
| yt-shorts candidate picking + loop | Script mode + ending/loop in fixes; shorts.py vendored |
| yt-chapters, yt-seo, yt-comment, yt-plan, yt-research, yt-audit | Vendored in full; SKILL.md routes agents to them (adjacent workflow, not video scoring) |
| Tests + fixtures | Vendored; our own 9 unit tests in `tests/` |

### 4. rsc-harness-viral-score (fixed rubric)
| Capability | Where it lives now |
|---|---|
| 10 criteria, frozen weights (hook 20, retention 20, emotion 15, share 10, comments 10, clarity/density/originality/context/story 5) | `rsc_harness_score` computed exactly with those weights from measured dimensions |
| Automatic stacking penalties (weak hook −10, slow intro −8, context −10, pauses −5, generic −8, no emotion −10, ending −5) | Penalty engine (mapped to measured triggers, same magnitudes where applicable) |
| Score before rendering; rank batch + cut-off | `--script` mode; tournament ranking with verdict cut-off |
| Verdict bands | Owner gates override: ≥75 publish, 60–74 fix one lever, <60 reject (stricter than source) |
| Anti-patterns (score clip not topic, no weight tweaking, justify lows with timestamps) | SKILL.md rules + evidence string on every dimension |

### 5. mergedmedia virality-analyzer (Higgsfield predictor wrapper)
| Capability | Where it lives now |
|---|---|
| hook / viral_potential / overall / brain_engagement / sustain / peak scores | `hook_score_0_100`, composite, `sustain_0_100`, `peak_second` (local proxies, no external API) |
| 5 cortical regions incl. DMN lower-is-better | Mapped to emotion/attention proxies; DMN-crash idea → late-peak + dead-zone flags. **Not** claimed as neuroscience |
| Verdict table PASS/MARGINAL/RECUT HOOK/KILL + conservative-wins | Verdict engine incl. RECUT HOOK flag; owner gates are primary |
| >16s auto-trim first 15.5s for predictor cap | Not needed locally (full video analyzed); hook window still scored separately |
| Cinematic HTML dashboard + WHY layer | `--out` writes `dashboard.html` (original code, owner palette) |
| Variant tournament (hook → potential → peak) | Multi-target CLI ranking, same priority |
| Higgsfield MCP upload/poll, credit cost | **Excluded**: external paid dependency; local pipeline replaces it. Original skill vendored for those who have the connector |
| Disclaimer "predictive proxy, not guaranteed" | Carried verbatim in every report |

## Owner rules layered on top (not from sources)
- Gates: **≥75 publish, 60–74 fix one lever + re-score once, <60 reject**.
- **Arabic garble = hard veto** regardless of score (`--arabic-garbled`).
- Viral probability is an **interval capped at 35%**, never certainty.
- Thumbnail rule: glossy 3D-kids stickman, ≤4-word hook, zero title duplication.
- Title 35–50 chars; text safe zones x120–888 / y288–1248 (1080×1920).
- Bounded hill-climbing next iteration: one lever, keep only gain above noise.
