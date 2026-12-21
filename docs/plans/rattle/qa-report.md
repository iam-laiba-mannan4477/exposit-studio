# QA report: Rattle short (G3 + pro polish pass, 2026-12-21)

**Status: APPROVED by Laiba (2026-12-22); posted. Final QC and e2e sync passed on the exported MP4s (see "G4 final" below).**

Material: out/stills_sheet.png (15 stills), out/preview_rattle_540x960.mp4 (52.7 s, scenes only; end slides join at G4),
out/qa/sync.md (full table), motion_check.py (quiet-window finder).

## Script
- Lint (script-lint.md): PASS, 0 errors. Narration: Chatterbox best-of-N takes, CTC aligned (all words measured), 49.83 s.

## Sync (sync_check.py): 158 cues, 0 failures
Every beat, sound effect, camera shake and score marker lands 0.10 s before .. 0.05 s after its measured word. Exempt and listed in the
table: camera pushes (they ease in over 0.7 s and lead their word on purpose) and the whoosh on each outgoing transition (structure,
fixed time). The riser before the title is checked by where it ENDS (it ends on the "Rattle." beat). J-cut 0.12 s.

## Pro polish pass: what changed
1. Motion: every reveal is a spring with anticipation and overshoot (0.85 -> 1.06 -> 1.0), custom ease-out / in-out curves for moves.
2. Stagger 40-80 ms: subtitle words, "Rust-like / dependently typed" chips, AGENT / SKILLS, edit / binary, stopwatch ticks, code-card lines, THE CATCH letters.
3. Motion blur: ghost copies on the ANTHROPIC / RATTLE slam, the stamps, the falling code flood and cards, the stopwatch hand; 8-copy whip blur and a radial ghost blur on zoom/push transitions.
4. Secondary motion: landing wobble, one glow pulse on every landing, sparks and shock rings on slams, stamps, seal, snap of the stopwatch.
5. Depth: three parallax layers in every scene (dotted grid + embers far, content, dust and bokeh near), drifting constantly.
6. Camera: handheld float, settle on arrival, key-word push-ins, a shake after every slam and stamp (amplitude 6-18 px) with an impact flash.
7. Transitions: no plain fades (the template's 0.3 s fade is off). Whip pans with blur (2->3, 4->5), zoom-throughs (1->2, 3->4 into the CPU, 5->6 into the stopwatch), push (6->7); the code card morphs into the head of the proof chain.
8. Kinetic type on the spoken words: "who / checks / it?", "what it NEEDS / what it PROMISES", "down to the x86 machine code", THE CATCH.
9. Light: a light sweep across RATTLE and across the PROVED seal, additive bloom on glows, vignette, warm soft-light grade, template grain.
10. Hook: ANTHROPIC slams on frame 1 (the title word is not spoken until 3.9 s, so the RATTLE slam stays on its word): bass hit, shock ring, sparks, flash, shake in the first 0.3 s.
11. Sound: riser that ends on the RATTLE slam, bass hit + music hit + thud + glitch on it, whoosh on every transition, typing ticks, stopwatch ticks, stamp + thud + music hit on the catch stamps, shimmer and chime on glows and the seal, music hit on "needs" and on the CPU check; -14 LUFS, effects 23 dB under the voice, music 29 dB under it.
12. Motion check (motion_check.py, frame difference at 10 fps): no quiet window of 1 s or more. It found four (s3 typing, s4 opening, s7 card) and they were fixed: a scan light on the code and result card, a ring of orbiting code in the s4 opening, a push-in on the code card.

## Found and fixed
- Kinetic words overlapped when the emphasised word scaled up ("whochecks", "what itpromises"): wider word gap, smaller emphasis.
- Earlier layout fixes (AnTT chip over the first node, stopwatch readout over the goal tag, pile shape, card density) still hold.

## Open
- Five stamps in the catch scene (NOT MAINTAINED is spoken), as agreed. Blender skipped as agreed.
- I cannot listen: the pronunciations of "x eighty-six" and "Rattle", and the balance of the new sound effects, need Laiba's ears.
- Final QC suite (qc_final), e2e sync on the decoded export and the end slides: G4. Rendering is slower now (about 5.5 min for the 540p preview), so the 1080p render needs a long run in Laiba's window.

## G4 prep (2026-12-21): end-to-end sync on the decoded preview
- Finding: the board-level sync check passed, but decoding the mixed MP4 and timing its words showed every scene from s2 on landed 0.07-0.13 s LATE (the J-cut moves the voice 0.12 s ahead of the picture clock; the cue clock did not follow). Fix in board.py: every beat, sound and push offset in a J-cut scene moves 0.12 s earlier; sync_check.py now compares against the voice as exported; s3 and s6 get 0.31 s / 0.22 s lead-in padding so nothing lands before the picture starts (total +0.53 s).
- Result (final_qa.py preview, decoded audio, CTC): 146/146 words measured, 140 cues 0 failures (-0.10..+0.05 s), 13 slams show their impact frame within -0.10..+0.20 s. Board sync check: 158 cues 0 failures. Preview 53.3 s.
- Subtitle on the title card made smaller (46 px) so it keeps a 90 px margin on both sides.

## G4 final (2026-12-22): both exports rendered at 1080x1920 and checked on the decoded MP4s (final_qa.py)
- video-instagram.mp4 61.47 s, 13.7 MB (content 53.30 s + TechHub end slide 8.17 s); video-youtube-short.mp4 62.20 s, 13.9 MB (end slide 8.90 s). End audio: the approved end.wav / end-yt.wav from p7d3d7219a3, whole.
- Final QC: PASS on both. Spec h264 yuv420p 1080x1920 30 fps AAC 48 kHz faststart; loudness -14.1 LUFS, true peak -1.8 / -1.9 dBTP; levels ok; thumbnails ok at 168x94 (contrast 11.5 / 11.4); no clipping.
- e2e sync (decoded audio, CTC): offset +0.0 ms, 161/161 and 163/163 words measured, 140 cues 0 failures each, 13 slams 0 failures each.
- Warning (not an error): banding CAMBI 17.1 (IG) / 17.2 (YT) against a limit of 5. Likely the dark vignette/gradient backgrounds at CRF 23; the review should look at dark areas on a phone. Not changed.
- Files: docs/plans/rattle/out/export/ (git-ignored): video-instagram.mp4, cover.png, caption-instagram.txt, video-youtube-short.mp4, thumbnail-youtube.png, youtube.txt, qa-final.md. Post texts are also tracked in docs/plans/rattle/posts/.
