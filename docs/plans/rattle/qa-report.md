# QA report: Rattle short (G3, 2026-12-21)

Material: out/stills_sheet.png (11 stills), out/preview_rattle_540x960.mp4 (52.7 s, scenes only; end slides join at G4),
out/qa/sync.md (full table).

## Script
- Lint (script-lint.md): PASS, 0 errors. Reviewer fixes and owner edits applied; "AI models" replaces "coding models" (Chatterbox said "coating").
- Narration: Chatterbox best-of-N takes, CTC aligned (all words measured), 49.83 s total.

## Sync (sync_check.py): 106 cues, 0 failures
Every beat, sound effect and score marker lands 0.10 s before .. 0.05 s after its measured word. Camera pushes ease in over 0.7 s and
lead their word on purpose (exempt, listed in the table). J-cut 0.12 s.

## Found and fixed during the visual pass
- AnTT chip overlapped the first chain node and the travelling check touched the node border: nodes moved down, chip centred above, check moved out.
- Stopwatch readout overlapped the goal tag: watch moved up, tag and readout separated.
- Reviewer's pile was a hard-edged block: now a smooth hill with an accent edge. Code cards in the AI scene were too small and sparse: larger, more of them.
- "code"/"proof" connectors crossed the skill cards: replaced by short arrows.
- Hook window was small and empty for the first 1.5 s: bigger window, typing starts earlier.

## Open / to decide at G3
- Five stamps in the catch scene (the brief says four): "NOT MAINTAINED" is spoken, so it gets its own stamp.
- Blender shots are NOT built (see the G3 message): 2D versions carry the proof chain and the stack idea.
- Final QC suite (qc_final), e2e sync on the decoded export and end slides: G4.
