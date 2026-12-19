# Virality Report — youssef-healing-film/final_upscaled.mp4 (owner video, 50s)

**Verdict: FIX — one named lever, re-score once**  |  **Score 74.4/100** (interval 68.4–80.4)  |  RSC harness 77.2/100  |  Viral probability interval 12.0–20.4% (capped 35%, never certainty)

- Duration 50.0s, 1080x1920, fps 24.0, audio aac, platform shorts
- Hook 90/100, sustain 98.7/100, peak at 32.0s, frames sampled 100

| Dimension | Weight | Score/10 | Points | Evidence |
|---|---:|---:|---:|---|
| first_frame | 10 | 8.0 | 8.0 | Frame0 brightness 65.0, contrast 43.3, black 9% |
| hook_0_3s | 15 | 9 | 13.5 | visual change 0-3s avg 12.2; hook text: 'تعبت سنين في مشروعك وما كبرش؟ وبعدين؟' |
| retention_architecture | 15 | 9.5 | 14.2 | 93 visual resets, longest static 2.0s, sustain proxy 99/100, peak at 32.0s |
| emotion_arousal | 10 | 9.7 | 9.7 | emotion words 1 (density 0.143), colorfulness 30, motion avg 16.9 |
| story_clarity_density | 10 | 6.5 | 6.5 | 7 transcript words, 0.1 words/s, 2 questions, 0 numbers |
| shareability | 10 | 6 | 6.0 | emotion + direct-address + curiosity proxies; verify a named recipient would send it |
| comment_worthiness | 5 | 9 | 4.5 | 2 spoken questions; closing question present |
| packaging_title_thumbnail | 10 | 6 | 6.0 | title 37 chars (35-50 ideal), curiosity ['وبعدين'], thumb contrast 44.6; owner rule: glossy 3D-kids stickman thumbnail, <=4-word hook, zero title duplication |
| pacing_sound | 5 | 6.0 | 3.0 | mean -17.9 dB, max -1.6 dB, longest silence 1.19s |
| platform_fit | 5 | 10 | 5.0 | 9:16 vertical; 50s within 60s sweet spot; keep text in safe zones (x120-888, y288-1248 on 1080x1920) |
| originality_context | 5 | 6.0 | 3.0 | proxy default 6/10: agent/owner must judge novelty + standalone comprehension from the contact sheet (not machine-measurable) |

## Penalties (stack)
- −5 Engagement peak after 50% of duration (hook fails flag)

## Ranked fixes (one lever at a time)
1. **shareability** (6/10, +4.0 pts potential) — emotion + direct-address + curiosity proxies; verify a named recipient would send it
2. **packaging_title_thumbnail** (6/10, +4.0 pts potential) — title 37 chars (35-50 ideal), curiosity ['وبعدين'], thumb contrast 44.6; owner rule: glossy 3D-kids stickman thumbnail, <=4-word hook, zero title duplication
3. **story_clarity_density** (6.5/10, +3.5 pts potential) — 7 transcript words, 0.1 words/s, 2 questions, 0 numbers
4. **pacing_sound** (6.0/10, +2.0 pts potential) — mean -17.9 dB, max -1.6 dB, longest silence 1.19s
5. **originality_context** (6.0/10, +2.0 pts potential) — proxy default 6/10: agent/owner must judge novelty + standalone comprehension from the contact sheet (not machine-measurable)

**Next iteration:** Bounded hill-climbing: change ONLY the top lever (shareability), re-score, keep only if gain exceeds noise (~3 pts) and no hard gate regresses; max 2 rounds/stage, 3 final-whole.

## Warnings
- No transcript supplied and no local Whisper assumed: text dimensions use title/description only, interval widened. Pass --transcript file.srt for full scoring.

_Predictive proxy metrics, not guaranteed performance or clinical measures. Score is a calibrated interval._
