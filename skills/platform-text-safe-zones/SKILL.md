---
name: platform-text-safe-zones
description: Where on-screen text, captions, hooks, disclaimers, logos and CTAs may sit on 9:16 video per platform (TikTok, YouTube Shorts, Facebook/Instagram Reels) with pixel safe zones, overlay templates and a QC gate. Mandatory whenever a video carries burned text. Sister skills: arabic-video-typography (glyphs/fonts), arabic-ai-voice-pronunciation (spoken Arabic).
---

# Platform Text Safe Zones — أماكن الكلام على الفيديو

**Pipeline gate (mandatory):** if a video contains ANY burned text (hook, caption,
subtitle, disclaimer, price, logo, CTA), this skill runs at plan stage (layout
coordinates locked before render) and at QC stage (overlay check on frames).
No text element ships outside the safe box of its target platform. Cross-posted
video uses the MASTER box (intersection of all platforms).

## Official safe zones, 1080×1920 (checked 2026-12-15)

Platforms publish safe zones for ADS; organic UI overlays sit in the same
places (minus ad CTA), so ad templates are the safe working spec. Interfaces
change without notice — re-verify before a large run, preview in-app always.

| Platform | Top clear | Bottom clear | Left | Right | Safe box |
|---|---|---|---|---|---|
| TikTok In-Feed (official template 720×1280 ×1.5) | 240 | 660 | 120 | 120; **300 from y=840 down** (button column x780–960) | x120–960, y240–1260; below y840 x≤780 |
| YouTube vertical/Shorts ads (Google diagram) | 288 | 672 | 48 | 192 | x48–888, y288–1248 |
| Meta FB/IG Reels (14%/35%/6%) | 269 | 672 (**768 with disclaimer**) | 65 | 65; right column x≥853 unsafe in lower 40% | x65–1015, y269–1248 (y≤1152 with disclaimer) |
| **MASTER cross-post (use this by default)** | **288** | **672** | **120** | **300 below y840** | **x120–888, y288–1248; below y840 x120–780** |

What covers what: top = tabs/search/status; right rail = avatar, like, comment,
save, share, sound disc; bottom = username, title/caption, sound, progress bar,
ad CTA. Long post captions shrink the zone further — keep post caption short.

## Layout coordinates (MASTER, 1080×1920) — lock before render
Text column is **left-of-centre: centre x≈450, not 540** (right rail eats the rest).
Arabic RTL text starts from the right, so the right rail is doubly dangerous.

| Element | Box (x, y) | Size |
|---|---|---|
| Text hook (frame 0, TOP pill/banner) | x140–760, **y300–420** | pill/banner treatment (named option, e.g. yellow pill); 84–120px ExtraBold, ≤4 words/line; 2-line hook may extend to y560 ONLY if pill zone insufficient — declare which; never below eye line |
| Face/eyes + EYE-LINE LOCK | face y560–900, x140–760; **eyes on eye-line y≈640 (band y600–700)** | eye y within ±20px across cuts AND zoom/punch-in; zoom scales around eye line, never drifts eyes up/down; never under caption block |
| Disclaimer pill (persistent) | x140–760, y880–970 | 36–44px, white 90% on black 55% pill |
| Captions (burned, LOWER-MIDDLE zone) | x140–760, **y990–1240** | word-by-word synced, below eye line, above error zone; 60–80px bold, ≤25 chars/line Arabic, 2 lines |
| Lower-third name | x140–700, y760–860 | 48–60px |
| Price/CTA chip | x140–700, y300–420 or above captions | 64–84px, never right rail |
| Logo/watermark | x140–360, y300–420 | small, quiet; never bottom/right |

**Correction of earlier guidance:** captions at y1240–1480 sit UNDER platform
UI (bottom clear starts y1248). Captions must END by y1240. Disclaimer never
in bottom strip; above captions or top-safe pill.

## Owner order 2026-12-21 — text placement from reel (all video repos EXCEPT explainer)
Source: Facebook reel by عبدالرحمن خالد, posted 2026-12-14 as shown,
https://www.facebook.com/reel/1546305397326050/ (~10s loop, talking head).
Owner: «ظبط من دى اماكن الكتابة فى كل الريبوز الفيديوهات اللى عندى ما عادا
الاكسبلينر». Honest note: the reel gave positions QUALITATIVELY (eyes here /
caption here / text hook at top / green safe zone / red error zone / keep
eyes at same level when zooming) and no numbers; every pixel value below is
our measured MASTER system above, reconciled with the reel's checklist.
Explainer repos/skills are EXCLUDED from this order by the owner.

1. **Text hook at TOP:** hook pill/banner zone **x140–760, y300–420** (inside
   safe top). Longer 2-line hook may extend to y560 only if the pill zone is
   insufficient — declare which in the plan. Frame-0 text hook never below
   the eye line.
2. **Eye-line lock:** eyes fixed at **eye-line y≈640 (band y600–700)**, face
   y560–900. Across cuts AND zoom/punch-in, eye y stays within **±20px**;
   zoom scales around the eye line, never drifts eyes up/down. Applies to
   talking-head/presenter/character close-ups in all formats (Closa, Noura,
   ads, stickman faces where applicable).
3. **Captions lower-middle:** **x140–760, y990–1240**, word-by-word synced,
   below the eye line, above the error zone (already law, now named).
4. **Green safe zone** = MASTER box **x120–888, y288–1248** (below y840
   x120–780). All text and critical content lives here.
5. **Red ERROR ZONE — hard veto, QC hard fail (not a warning):** top
   **y<288**, bottom strip **y1248–1920**, right rail **x780–1080 below
   y840**. No text, no eyes/face-critical, no product-critical content there
   under any circumstances. Caption CTA lives in post text, not burned low.

## Typography rules (essence: Bringhurst, Lupton, Ruder, Hochuli, Santa Maria)
- Hierarchy by size/weight/space, one message per zone: hook > caption > disclaimer.
  If everything shouts, nothing reads (Lupton: hierarchy is the message order).
- Grid first (Ruder/Müller-Brockmann): fixed text column x140–760, baseline
  rhythm, same position every caption — eye should not hunt (Hochuli: detail
  serves legibility; consistency is invisible quality).
- Measure: line length by characters not width (Bringhurst); Arabic vertical
  ≈25 chars/line, ≤2 lines (BBC vertical: 3 max, line height 3.9–4.5% of
  frame height ≈75–86px; Netflix Arabic: 42 chars landscape, 20 cps).
- Reading speed ≤20 cps Arabic, ≥0.83s per cue, sync to approved voice take.
- Contrast ≥4.5:1 (WCAG AA): white + 6–8px black stroke and/or 60–70% black
  box. One accent colour for the key word only. Test on brightest frame.
- Fonts/glyphs/RTL shaping: `arabic-video-typography` (full-glyph fonts,
  letter-spacing=0, split by words never letters, no emoji in burned text).
- Phone test: readable at ~6cm width / quarter-scale thumbnail, no zoom.

## Overlay templates + QC
- `templates/safe-zone-master-1080x1920.svg` (+ tiktok/youtube/meta variants):
  lay over any frame in editor/QC; red = covered, green = master safe box.
- `qc_safe_zones.py boxes.json` — validates every text box {name,x,y,w,h}
  against MASTER (or --platform tiktok|youtube|meta); exit 1 on violation.
- QC gate checklist: overlay on frame 0 + every caption change + disclaimer
  frame; no text in red; caption ends ≤y1240; disclaimer readable phone-size;
  glyph check per arabic-video-typography; in-app preview before publish.

## Sources (essence, checked 2026-12-15)
TikTok In-Feed safe-zone template (official file, measured ×1.5); Google Ads
vertical safe-zone diagram; Meta Ads Guide Reels 14/35/6 + disclaimer 40%;
BBC Subtitle Guidelines (vertical lines/size); Netflix Timed Text Arabic
(42 chars, 20 cps); Bringhurst *Elements of Typographic Style*; Lupton
*Thinking with Type* / *Type on Screen*; Ruder *Typographie*; Hochuli
*Detail in Typography*; Santa Maria *On Web Typography*. Own words; numbers
are platform-published or measured from platform files, labelled as such.

<!-- incomplete-list-open-loop:v1 -->
## Incomplete-List Open Loop (owner order 2026-12-19)
Where a list/table/checklist genuinely fits, consider the empty-table
retention pattern (`skills/incomplete-list-open-loop/SKILL.md`): Frame 0
shows a titled incomplete table/list/scale with named rows, muted-readable
(topic + stakes + open question in 2s, presentation-opening and
process-first compatible); rows fill one by one on beats, strongest/verdict
row last, completed table held at the end. Adaptation here: verdict/evidence table fills on story beats; strongest row last.
Declare row count + fill times in the brief/plan; every promised row paid
off, no fake/padded rows, safe-zone/168px readability, SFX or deliberate
silence per row fill. Bounded hill-climb tournament on list title, row
order, fill timing; measure stayed/VVSA, APV/completion, rewatch, share/save
vs comparable work, one variable per test. Evidence: Logan Forsyth breakdown
(8.3M -> 43.9M creator-reported repost example, not controlled proof).

<!-- hook-taxonomy-mandatory:v1 -->
## Hooks Mandatory (owner order 2026-12-20)
Every video/output from this skill MUST pass `hook-taxonomy-mandatory`
(36 hook types: anticipation, fake-out, danger, curiosity gap,
incomplete list, process-first, before/after, impossible number,
villain, confession, wrong-answer, countdown, comparison, shock,
question, pattern interrupt, audio/text hooks, and more). No script/
render without declared hook: types, source scene, Frame 0, 0-4 word
text, first line, first sound, open question, stakes, partial/full
payoff times. STORY LAW: open at the MOST EXCITING scene (cold open /
in medias res), withhold its outcome, then rewind/continue and return
to that scene for payoff; never setup/greeting/logo/title/definition
first. Muted 2s: topic+stakes+question. Hill-climb 5-8 hook TYPES ->
beam 3 -> blind pairwise; partial payoff ~25%, re-hook 40-60%, full
payoff + callback. Adaptation here: 0-4 word Frame-0 text hook, muted 168px readable, zero title duplication. Truth/Arabic veto;
measure VVSA/stayed + APV/completion, predicted vs realised logged.
