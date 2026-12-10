# QA report: What's the difference? #1

Pass 1 (2026-12-08): stills every 0.5 s (`qa.py`, 174 frames), automatic safe-zone and stillness checks, by-eye review of every sheet.

| # | Problem | Fix |
|---|---|---|
| 1 | Stick's pointer and cap crossed the kinetic text in most explanation frames | Stick moved right of centre (x 790); kinetic text in a left block below the cards, wraps to 2 lines |
| 2 | Missing articles: "THIS IS CONTAINER / LOAD BALANCER / API GATEWAY" | Kinetic text uses the narration's words: "A CONTAINER", "A VIRTUAL MACHINE", "AN API GATEWAY"... |
| 3 | Kinetic wording differed from narration ("FULL OS", "SHARED KERNEL", "SCHEDULE", "TIME PER REQUEST", "LOGIN, THEN PERMISSIONS"...) | Rewritten from the spoken words (<= 4 words); "usually" shown on the s10 timeline and in "USUALLY A LOAD BALANCER" |
| 4 | Right card empty for 1-2 s in every intro; s1 opened on two empty cards | Each card drops in with its label slam; s1 opens with the CONTAINER card and stack complete |
| 5 | Blank or black frames at transition midpoints (tear, flip, splat, whip, zoom) and studio fades | Incoming covers start half gone; whip/zoom are opaque camera moves; studio fade off (`no_fade`) |
| 6 | Pointer stopped ~400 px short of its target | Telescopic pointer; then stopped at the card's bottom edge under the target so it never crosses card labels (the diagram highlights the target) |
| 7 | HUD chips 12 px above the cards, burst and drift above the 230 px safe line | Chips at y 240 (46 px), cards moved down, flatter burst; devscenes' 1.03 drift disabled for pe_ scenes |
| 8 | Card borders at x 36 / 1041; push-in moved cards and feet outside | Card layer scaled 0.955; push-in 1.035 |
| 9 | P1 cards half empty in the intro | Stacks sit centred, slide down when the stopwatch race needs the top |
| 10 | P4: "/users" "/orders" labels on the route lines; "front door" touching the card edge | Path labels removed; door and label moved in |
| 11 | Close: Stick under Instagram's right-hand buttons | Stick at x 790 |

| 12 | Pointer (now reaching the card edge) crossed the top line of the kinetic text | Kinetic text block moved below Stick's pointing hand (y 1340, x 70-630); s10 timeline moved between the cards and the text |
| 13 | Diagram labels mixed lower and sentence case ("node", "one machine", "front door" next to "Load balancer", "Image") | All sentence case: Node, Run, One machine, Front door, Lanes, Replicas, Trip, Cars/hour, Ceiling, Boots, Usually; Blender labels too |
| 14 | Close card said "VM" where the pair card says "VIRTUAL MACHINE"; taglines not in the narration's words | "VIRTUAL MACHINE"; taglines: Shared kernel vs full OS, Build and run vs run at scale, Bigger server vs more servers, Spreads traffic vs front door, Who you are vs what's allowed, Trip time vs cars per hour |
| 15 | Tagline 5 clipped at the card edge | One tagline size (26 px) for all six; all fit |

## Pass 2 (after the fixes)

- Visual: `qa.py` re-run, 174 stills, every sheet reviewed. Automatic findings left are transition frames only (t = 0.0 of a scene while the tear, flip, splat, whip or zoom is still moving; the s13 cards flying in at 0.5 s) and Stick's arms swinging during one hop (s4 at 4.0 s, under 0.3 s). No static run over 1 s. Pointer tips land 12-32 px from their targets (18 px is the deliberate gap).
- Pass 3 (2026-12-09): "What's the difference?" now spoken in every intro (s3, s5, s7, s9, s11), on the word with the on-screen line and Stick's think pose; narration 83.34 s, content 91.34 s; qa.py re-run (186 stills), no new findings; narrated words match lines.py 13/13.
- Text: every kinetic line, card label, diagram label and close tagline proofread (list above). The kinetic text uses the narration's words, at most 4 words. "usually" appears wherever the script says it.
- Audio: each scene's narrated words match `lines.py` exactly (13/13). No clipped endings (last 50 ms of every clip is near silence). Pronunciations checked by playback (`out/pronunciations.wav`: API, APIs, CPU, VM; Kubernetes uses the default reading). Preview mix: -14.1 LUFS, music 29.4 dB under the voice (the brief asks for at least 28).

## Accepted, flagged for the owner

- Intros after a tear or flip show Stick on a fresh page for about 4 frames before the first card drops in (part of the transition).
- "read" / "admin" stay lower case: they are permission names.
- Cover, thumbnail, captions and youtube.txt are not written yet (export stage); they get the same proofread then.

## Pass 4: the Blender shots (first render, 2026-12-09)

Rendered fine with the OpenGL backend (s2 281 frames / 240 s, s4 264 frames / 185 s, peak 1.06 GB). QA with overlays found:

| # | Problem | Fix |
|---|---|---|
| 16 | 3D content sat at y 870-1290, behind Stick and the kinetic text | `params.place` moves the 3D layer into the card area (s2 dy -400, s4 dy -330); labels follow through `place_xy` |
| 17 | Stack layers unlabelled (the 3D shot explained less than the 2D card) | Anchors on every slab; skia labels Hardware, Host OS + kernel, Container runtime, App x3 / Hardware, Hypervisor, Guest OS x3 |
| 18 | White floor slab read as a plinth | Floor removed |
| 19 | Guest-OS dissolve barely visible | Fades to 0 and flattens |
| 20 | s4: pods floated in the sky for 4 s before scheduling; starting machine oversized | Pods hidden until they drop; machine starts at 1.5x, not 2.1x |
| 21 | "VIRTUAL MACHINE" pill label clipped | `fit` with a real width budget and a 24 px floor |
| 22 | Stopwatches overlapped the stacks | Moved under the stacks (y 1050); "Boots a full OS" capitalised |

Needs one re-render of s2 and s4 (new hashes 86169181..., 374e547d...).

## Pass 5 (2026-12-11): rendered Blender shots s2 and s4 with overlays

qa.py now uses the rendered shots (like gate.py). 186 stills; s2 and s4 checked frame by frame.

Render check: s2 `fae23fb95ea7714d` has the stack labels (anchors ct_hw, ct_os, ct_rt, ct_apps, vm_hw, vm_hv, vm_os, kernel, hyper), no floor slab, and the guest OS fades out. It is the new spec; it differed from the expected 86169181bc1045a7 only because the hash included overlay-only params. s4 `374e547daea0bf82` has the hidden pods and failed node.

| # | Problem | Fix |
|---|---|---|
| 23 | Overlay-only params (place, paper labels) were in the shot hash, so moving the layer meant a Blender re-render | blender3d.shot_hash drops `place` and `paper`; the existing renders were copied to the new hash folders (originals kept) |
| 24 | s2 stacks small and high; labels cramped | place dy -380, scale 1.3 |
| 25 | Stick's pointer aimed at the 2D card positions in Blender shots (missed the 3D layers) | aim() uses the 3D anchors in shots (guest OS, hypervisor, kernel, machine, nodes) |
| 26 | Pointer tip covered the layer labels and "One machine" | tip stops on the slab face right of the label |
| 27 | P1 stopwatches under Stick's cap | moved to y 900, under the stacks |
| 28 | "Five nodes" overlapped "Replicas: 3 to 5" | it now ends on "scaling" |

Accepted transitional frames: s2 +3.5 and +8.0 (pointer swinging between targets, under 0.3 s), s4 +4.0 (arms during the hop), plus the earlier transition frames at t=0.
