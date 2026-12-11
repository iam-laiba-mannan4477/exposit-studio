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

## Pass 6 (2026-12-11): sync fix, whole video

Every cue re-anchored to the current word timings (audio/*.timing.json from the latest narration), checked by
`sync_check.py` (run by `qa.py`). Rule: actions -0.10..+0.05 s from the word's start; poses and pointing -0.15..+0.05 s.

| # | Problem | Fix |
|---|---|---|
| 29 | Intro label slams and pen sounds landed 0.25 s after "This", not on the term; kinetic text appeared on "This" | Slam, text, pop and pen all on the term's first word ("container", "virtual", "Docker"...); pointing 0.1 s before it |
| 30 | Diagram builds started 0.15 s after the slam (12 diagrams); s4 2D pops 0.35 s and 0.2 s after their words; P1 stacks lifted 0.9 s early | All start on the word; the lift starts 0.1 s before "starts" |
| 31 | Cards dropped 0.32 s before their slam | 0.1 s drop that lands on the word |
| 32 | Pointing on "kernel" and "runs" was 0.1 s late; hops led by 0.25 to 0.5 s; s10 text 0.2 s early | Pointing and hops 0.1 s before the word; text on the word |
| 33 | s4 Blender: container pops 0.2 s and 0.1 s late, "Node down" label 0.3 s late, camera pull 0.2 s early | On the word (pull 0.1 s before). **Changes the s4 render: new hash 1745ee3e7c3b8227** |
| 34 | J-cut: incoming paper transitions covered the picture for 0.42 s (voice up to 0.3 s before the picture); music sections moved 0.3 s early | Incoming tear/flip/splat and zoom 0.30 s (picture clear at most 0.10 s after the voice); music J-cut 0.15 s |

Note: Kokoro (this model build) reports no word durations, so the word times are the narrator's estimates (each
sentence's measured length split by word length and punctuation). Sentence starts and ends are measured.

Sync check: 225 timed cues, 0 failures, 27 exempt (scene structure).

| scene | cue | word | word at (s) | action at (s) | offset | result |
|---|---|---|---|---|---|---|
| s1 | diagram: lslam | - | - | -1.20 | - | exempt: hook: the card is built on frame 1 |
| s1 | diagram: rslam | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | text: A CONTAINER | container. | 0.74 | 0.74 | +0.00 | ok |
| s1 | text: A VIRTUAL MACHINE | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | text: WHAT'S THE DIFFERENCE? | What's | 3.17 | 3.17 | +0.00 | ok |
| s1 | Stick: point-left -> L:label | container. | 0.74 | 0.64 | -0.10 | ok |
| s1 | Stick: hop | This #2 | 1.54 | 1.44 | -0.10 | ok |
| s1 | Stick: point-right -> R:label | virtual | 2.06 | 1.96 | -0.10 | ok |
| s1 | Stick: think | What's | 3.17 | 3.12 | -0.05 | ok |
| s1 | sound: score:sec:pulse | - | - | 0.00 | - | exempt: music starts |
| s1 | sound: pen | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | sound: pop | container. | 0.74 | 0.74 | +0.00 | ok |
| s1 | sound: pop | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | sound: hmm | What's | 3.17 | 3.17 | +0.00 | ok |
| s1 | sound: transition | - | - | 4.32 | - | exempt: transition out |
| s2 | diagram: full | full | 1.81 | 1.81 | +0.00 | ok |
| s2 | diagram: virtual | virtual #2 | 3.48 | 3.48 | +0.00 | ok |
| s2 | diagram: shares | shares | 5.55 | 5.55 | +0.00 | ok |
| s2 | diagram: seconds | starts | 7.96 | 7.96 | +0.00 | ok |
| s2 | text: FULL OPERATING SYSTEM | full | 1.81 | 1.81 | +0.00 | ok |
| s2 | text: VIRTUAL HARDWARE | virtual #2 | 3.48 | 3.48 | +0.00 | ok |
| s2 | text: SHARES THE HOST'S KERNEL | shares | 5.55 | 5.55 | +0.00 | ok |
| s2 | text: LIGHTER | lighter | 7.33 | 7.33 | +0.00 | ok |
| s2 | text: STARTS IN SECONDS | starts | 7.96 | 7.96 | +0.00 | ok |
| s2 | Stick: explain-pointer -> R:guestos | virtual | 0.27 | 0.17 | -0.10 | ok |
| s2 | Stick: explain-pointer -> R:hypervisor | virtual #2 | 3.48 | 3.38 | -0.10 | ok |
| s2 | Stick: hop | container | 5.03 | 4.93 | -0.10 | ok |
| s2 | Stick: aha | shares | 5.55 | 5.50 | -0.05 | ok |
| s2 | Stick: explain-pointer -> L:kernel | kernel, | 6.45 | 6.35 | -0.10 | ok |
| s2 | Stick: explain-pointer -> L:watch | starts | 7.96 | 7.86 | -0.10 | ok |
| s2 | sound: pop | full | 1.81 | 1.81 | +0.00 | ok |
| s2 | sound: pop | virtual #2 | 3.48 | 3.48 | +0.00 | ok |
| s2 | sound: pop | shares | 5.55 | 5.55 | +0.00 | ok |
| s2 | sound: pop | lighter | 7.33 | 7.33 | +0.00 | ok |
| s2 | sound: pop | starts | 7.96 | 7.96 | +0.00 | ok |
| s2 | sound: ding | shares | 5.55 | 5.55 | +0.00 | ok |
| s2 | sound: highlight | - | - | 8.62 | - | exempt: end-of-scene highlight |
| s2 | sound: tear | - | - | 8.95 | - | exempt: transition out |
| s2 | 3D: guest OS dissolves | shares | 5.55 | 5.57 | +0.01 | ok |
| s2 | 3D: kernel glows | kernel, | 6.45 | 6.47 | +0.01 | ok |
| s3 | diagram: lslam | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | diagram: rslam | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | text: DOCKER | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | text: KUBERNETES | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | text: WHAT'S THE DIFFERENCE? | What's | 2.88 | 2.88 | +0.00 | ok |
| s3 | Stick: point-left -> L:label | Docker. | 0.70 | 0.60 | -0.10 | ok |
| s3 | Stick: hop | This #2 | 1.40 | 1.30 | -0.10 | ok |
| s3 | Stick: point-right -> R:label | Kubernetes. | 1.90 | 1.80 | -0.10 | ok |
| s3 | Stick: think | What's | 2.88 | 2.83 | -0.05 | ok |
| s3 | sound: pen | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | sound: pen | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | sound: pop | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | sound: pop | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | sound: hmm | What's | 2.88 | 2.88 | +0.00 | ok |
| s3 | sound: transition | - | - | 4.32 | - | exempt: transition out |
| s3 | J-cut: tear in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s4 | diagram: builds | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | diagram: runs | runs | 1.14 | 1.14 | +0.00 | ok |
| s4 | diagram: scheduling | scheduling, | 4.97 | 4.97 | +0.00 | ok |
| s4 | diagram: scaling | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | diagram: restarting | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | text: BUILDS AND RUNS | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | text: MANY MACHINES | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | text: SCHEDULING | scheduling, | 4.97 | 4.97 | +0.00 | ok |
| s4 | text: SCALING | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | text: RESTARTING | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | Stick: hop | Docker | 0.13 | 0.15 | +0.02 | ok |
| s4 | Stick: explain-pointer -> L:image | builds | 0.52 | 0.42 | -0.10 | ok |
| s4 | Stick: explain-pointer -> L:machine | runs | 1.14 | 1.04 | -0.10 | ok |
| s4 | Stick: hop | Kubernetes | 2.33 | 2.23 | -0.10 | ok |
| s4 | Stick: aha | many | 3.99 | 3.94 | -0.05 | ok |
| s4 | Stick: explain-pointer -> R:nodes | scheduling, | 4.97 | 4.87 | -0.10 | ok |
| s4 | Stick: explain-pointer -> R:counter | scaling | 5.77 | 5.67 | -0.10 | ok |
| s4 | Stick: explain-pointer -> R:fail | restarting | 6.48 | 6.38 | -0.10 | ok |
| s4 | sound: pop | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | sound: pop | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | sound: pop | scheduling, | 4.97 | 4.97 | +0.00 | ok |
| s4 | sound: pop | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | sound: pop | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | sound: ding | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | sound: highlight | - | - | 8.04 | - | exempt: end-of-scene highlight |
| s4 | sound: flip | - | - | 8.37 | - | exempt: transition out |
| s4 | 3D label: One machine | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | 3D label: Five nodes | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | 3D label: Replicas: 3 to 5 | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | 3D label: Node down: pod moved | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | 3D: container pops | builds | 0.52 | 0.53 | +0.01 | ok |
| s4 | 3D: container pops | runs | 1.14 | 1.13 | -0.00 | ok |
| s4 | 3D: container pops | containers. | 1.42 | 1.43 | +0.02 | ok |
| s4 | 3D: camera pulls back | Kubernetes | 2.33 | 2.23 | -0.09 | ok |
| s4 | 3D: pods scheduled | scheduling, | 4.97 | 4.97 | -0.01 | ok |
| s4 | 3D: replicas 3 to 5 | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | 3D: node fails | restarting | 6.48 | 6.47 | -0.02 | ok |
| s5 | diagram: lslam | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | diagram: rslam | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | text: VERTICAL SCALING | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | text: HORIZONTAL SCALING | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | text: WHAT'S THE DIFFERENCE? | What's | 3.71 | 3.71 | +0.00 | ok |
| s5 | Stick: point-left -> L:label | vertical | 0.67 | 0.57 | -0.10 | ok |
| s5 | Stick: hop | This #2 | 1.89 | 1.79 | -0.10 | ok |
| s5 | Stick: point-right -> R:label | horizontal | 2.34 | 2.24 | -0.10 | ok |
| s5 | Stick: think | What's | 3.71 | 3.66 | -0.05 | ok |
| s5 | sound: pen | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | sound: pen | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | sound: pop | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | sound: pop | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | sound: hmm | What's | 3.71 | 3.71 | +0.00 | ok |
| s5 | sound: transition | - | - | 5.16 | - | exempt: transition out |
| s5 | J-cut: flip in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s6 | diagram: CPU | CPU | 2.17 | 2.17 | +0.00 | ok |
| s6 | diagram: adds | adds | 4.12 | 4.12 | +0.00 | ok |
| s6 | diagram: ceiling | ceiling. | 6.34 | 6.34 | +0.00 | ok |
| s6 | diagram: load | load | 8.74 | 8.74 | +0.00 | ok |
| s6 | text: MORE CPU AND MEMORY | more | 1.84 | 1.84 | +0.00 | ok |
| s6 | text: ADDS MORE SERVERS | adds | 4.12 | 4.12 | +0.00 | ok |
| s6 | text: HITS A CEILING | hits | 5.96 | 5.96 | +0.00 | ok |
| s6 | text: USUALLY A LOAD BALANCER | needs | 8.23 | 8.23 | +0.00 | ok |
| s6 | Stick: hop | Vertical | 0.13 | 0.15 | +0.02 | ok |
| s6 | Stick: explain-pointer -> L:bars | CPU | 2.17 | 2.02 | -0.15 | ok |
| s6 | Stick: hop | Horizontal | 3.48 | 3.38 | -0.10 | ok |
| s6 | Stick: explain-pointer -> R:servers | adds | 4.12 | 4.02 | -0.10 | ok |
| s6 | Stick: aha | hits | 5.96 | 5.86 | -0.10 | ok |
| s6 | Stick: explain-pointer -> R:lb | load | 8.74 | 8.59 | -0.15 | ok |
| s6 | sound: pop | more | 1.84 | 1.84 | +0.00 | ok |
| s6 | sound: pop | adds | 4.12 | 4.12 | +0.00 | ok |
| s6 | sound: pop | hits | 5.96 | 5.96 | +0.00 | ok |
| s6 | sound: pop | needs | 8.23 | 8.23 | +0.00 | ok |
| s6 | sound: ding | hits | 5.96 | 5.96 | +0.00 | ok |
| s6 | sound: highlight | - | - | 9.32 | - | exempt: end-of-scene highlight |
| s7 | diagram: lslam | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | diagram: rslam | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | text: A LOAD BALANCER | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | text: AN API GATEWAY | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | text: WHAT'S THE DIFFERENCE? | What's | 3.73 | 3.73 | +0.00 | ok |
| s7 | Stick: point-left -> L:label | load | 0.78 | 0.68 | -0.10 | ok |
| s7 | Stick: hop | This #2 | 1.84 | 1.74 | -0.10 | ok |
| s7 | Stick: point-right -> R:label | API | 2.57 | 2.47 | -0.10 | ok |
| s7 | Stick: think | What's | 3.73 | 3.68 | -0.05 | ok |
| s7 | sound: pen | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | sound: pen | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | sound: pop | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | sound: pop | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | sound: hmm | What's | 3.73 | 3.73 | +0.00 | ok |
| s7 | sound: transition | - | - | 5.18 | - | exempt: transition out |
| s8 | diagram: front | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | diagram: authentication | authentication, | 5.73 | 5.73 | +0.00 | ok |
| s8 | diagram: rate | rate | 6.75 | 6.75 | +0.00 | ok |
| s8 | diagram: routing | routing | 7.85 | 7.85 | +0.00 | ok |
| s8 | text: SPREADS TRAFFIC | spreads | 0.97 | 0.97 | +0.00 | ok |
| s8 | text: THE FRONT DOOR | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | text: AUTHENTICATION | authentication, | 5.73 | 5.73 | +0.00 | ok |
| s8 | text: RATE LIMITS | rate | 6.75 | 6.75 | +0.00 | ok |
| s8 | text: ROUTING | routing | 7.85 | 7.85 | +0.00 | ok |
| s8 | Stick: hop | A | 0.13 | 0.15 | +0.02 | ok |
| s8 | Stick: explain-pointer -> L:servers | spreads | 0.97 | 0.87 | -0.10 | ok |
| s8 | Stick: hop | gateway | 3.00 | 2.90 | -0.10 | ok |
| s8 | Stick: aha | front | 3.91 | 3.86 | -0.05 | ok |
| s8 | Stick: explain-pointer -> R:key | authentication, | 5.73 | 5.63 | -0.10 | ok |
| s8 | Stick: explain-pointer -> R:gauge | rate | 6.75 | 6.65 | -0.10 | ok |
| s8 | Stick: explain-pointer -> R:routes | routing | 7.85 | 7.75 | -0.10 | ok |
| s8 | sound: pop | spreads | 0.97 | 0.97 | +0.00 | ok |
| s8 | sound: pop | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | sound: pop | authentication, | 5.73 | 5.73 | +0.00 | ok |
| s8 | sound: pop | rate | 6.75 | 6.75 | +0.00 | ok |
| s8 | sound: pop | routing | 7.85 | 7.85 | +0.00 | ok |
| s8 | sound: ding | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | sound: highlight | - | - | 9.29 | - | exempt: end-of-scene highlight |
| s8 | sound: splat | - | - | 9.62 | - | exempt: transition out |
| s9 | diagram: lslam | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | diagram: rslam | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | text: AUTHENTICATION | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | text: AUTHORIZATION | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | text: WHAT'S THE DIFFERENCE? | What's | 3.60 | 3.60 | +0.00 | ok |
| s9 | Stick: point-left -> L:label | authentication. | 0.72 | 0.62 | -0.10 | ok |
| s9 | Stick: hop | This #2 | 1.91 | 1.81 | -0.10 | ok |
| s9 | Stick: point-right -> R:label | authorization. | 2.43 | 2.33 | -0.10 | ok |
| s9 | Stick: think | What's | 3.60 | 3.55 | -0.05 | ok |
| s9 | sound: pen | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | sound: pen | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | sound: pop | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | sound: pop | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | sound: hmm | What's | 3.60 | 3.60 | +0.00 | ok |
| s9 | sound: transition | - | - | 5.05 | - | exempt: transition out |
| s9 | J-cut: splat in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s10 | diagram: who | who | 1.20 | 1.20 | +0.00 | ok |
| s10 | diagram: allowed | allowed | 3.76 | 3.76 | +0.00 | ok |
| s10 | diagram: login | login | 5.36 | 5.36 | +0.00 | ok |
| s10 | text: WHO YOU ARE | who | 1.20 | 1.20 | +0.00 | ok |
| s10 | text: WHAT YOU'RE ALLOWED | what | 3.17 | 3.17 | +0.00 | ok |
| s10 | text: LOGIN FIRST, PERMISSIONS SECOND | login | 5.36 | 5.36 | +0.00 | ok |
| s10 | Stick: hop | Authentication | 0.13 | 0.15 | +0.02 | ok |
| s10 | Stick: explain-pointer -> L:scanner | asks | 0.93 | 0.83 | -0.10 | ok |
| s10 | Stick: hop | Authorization | 2.16 | 2.06 | -0.10 | ok |
| s10 | Stick: explain-pointer -> R:locked | asks #2 | 2.90 | 2.80 | -0.10 | ok |
| s10 | Stick: aha | login | 5.36 | 5.31 | -0.05 | ok |
| s10 | sound: pop | who | 1.20 | 1.20 | +0.00 | ok |
| s10 | sound: pop | what | 3.17 | 3.17 | +0.00 | ok |
| s10 | sound: pop | login | 5.36 | 5.36 | +0.00 | ok |
| s10 | sound: ding | login | 5.36 | 5.36 | +0.00 | ok |
| s10 | sound: highlight | - | - | 6.77 | - | exempt: end-of-scene highlight |
| s10 | sound: transition | - | - | 7.16 | - | exempt: transition out |
| s11 | diagram: lslam | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | diagram: rslam | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | text: LATENCY | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | text: THROUGHPUT | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | text: WHAT'S THE DIFFERENCE? | What's | 2.77 | 2.77 | +0.00 | ok |
| s11 | Stick: point-left -> L:label | latency. | 0.74 | 0.64 | -0.10 | ok |
| s11 | Stick: hop | This #2 | 1.55 | 1.45 | -0.10 | ok |
| s11 | Stick: point-right -> R:label | throughput. | 1.95 | 1.85 | -0.10 | ok |
| s11 | Stick: think | What's | 2.77 | 2.72 | -0.05 | ok |
| s11 | sound: pen | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | sound: pen | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | sound: pop | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | sound: pop | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | sound: hmm | What's | 2.77 | 2.77 | +0.00 | ok |
| s11 | sound: transition | - | - | 4.22 | - | exempt: transition out |
| s11 | J-cut: whip in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s12 | diagram: other | other | 7.28 | 7.28 | +0.00 | ok |
| s12 | text: HOW LONG IT TAKES | how | 0.84 | 0.84 | +0.00 | ok |
| s12 | text: REQUESTS PER SECOND | how #2 | 3.60 | 3.60 | +0.00 | ok |
| s12 | text: TRIP TIME | trip | 6.37 | 6.37 | +0.00 | ok |
| s12 | text: CARS PER HOUR | cars | 7.78 | 7.78 | +0.00 | ok |
| s12 | Stick: hop | Latency | 0.13 | 0.15 | +0.02 | ok |
| s12 | Stick: explain-pointer -> L:watch | how | 0.84 | 0.74 | -0.10 | ok |
| s12 | Stick: hop | Throughput | 2.88 | 2.78 | -0.10 | ok |
| s12 | Stick: explain-pointer -> R:meter | many | 3.81 | 3.71 | -0.10 | ok |
| s12 | Stick: aha | trip | 6.37 | 6.32 | -0.05 | ok |
| s12 | Stick: explain-pointer -> R:lanes | other | 7.28 | 7.18 | -0.10 | ok |
| s12 | sound: pop | how | 0.84 | 0.84 | +0.00 | ok |
| s12 | sound: pop | how #2 | 3.60 | 3.60 | +0.00 | ok |
| s12 | sound: pop | trip | 6.37 | 6.37 | +0.00 | ok |
| s12 | sound: pop | cars | 7.78 | 7.78 | +0.00 | ok |
| s12 | sound: ding | trip | 6.37 | 6.37 | +0.00 | ok |
| s12 | sound: highlight | - | - | 8.26 | - | exempt: end-of-scene highlight |
| s12 | sound: transition | - | - | 8.65 | - | exempt: transition out |
| s13 | diagram: grid | - | - | -0.25 | - | exempt: close: the grid opens with the scene |
| s13 | diagram: save | Save | 2.69 | 2.69 | +0.00 | ok |
| s13 | text: SAVE THIS | Save | 2.69 | 2.69 | +0.00 | ok |
| s13 | text: WHICH PAIR NEXT? | which | 4.00 | 4.00 | +0.00 | ok |
| s13 | Stick: explain | Six | 0.23 | 0.13 | -0.10 | ok |
| s13 | Stick: thumbs-up | Save | 2.69 | 2.59 | -0.10 | ok |
| s13 | sound: pop | - | - | 0.02 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.04 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.13 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.22 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.31 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.40 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: ding | Save | 2.69 | 2.69 | +0.00 | ok |
| s13 | sound: pop | which | 4.00 | 4.00 | +0.00 | ok |
| s13 | sound: score:sec:end | - | - | 5.29 | - | exempt: music ending |
| s13 | J-cut: zoom in covers the picture until 0.30 | Six | 0.23 | 0.30 | +0.07 | ok |
| all | music section changes lead the cut by 0.15 s | - | - | - | -0.15 | ok |

## Pass 7 (2026-12-11): script lines after the independent review

Owner's wording: s2 "...a full operating system, with its own kernel."; s10 "One checks identity. The other checks
permissions."; s12 "One is trip time. The other is how many cars get through."; s13 "From containers to latency: six
differences worth knowing for your next interview." (c1). Re-narrated: 86.55 s of narration, 94.54 s of content.

| # | Problem | Fix |
|---|---|---|
| 35 | s2 text "VIRTUAL HARDWARE" and the pointing cued on the second "virtual" (no longer spoken) | "ITS OWN KERNEL" on "own"; pointing at the guest OS on "full" and "own" |
| 36 | s10 timeline showed "Login -> Permissions" with "Usually": an order the script no longer states | Two checks side by side (Identity check on "identity", Permission check on "permissions"), no arrow; text "CHECKS IDENTITY" / "CHECKS PERMISSIONS" |
| 37 | s12 "CARS PER HOUR" no longer matched the narration | "CARS GET THROUGH" on "cars" (the kinetic text takes at most four words) |
| 38 | Cheat sheet P6 tagline "Trip time vs cars per hour"; "...cars that get through" overflowed the card | "Trip time vs how many cars" |
| 39 | Owner: define "kernel" on screen | "kernel = the core of the operating system" under the cards on P1's first "kernel", until just before "starts"; moved left of Stick (it touched his cap after the hop) |

qa.py: 193 stills; automatic findings are transition frames only (s12 +9.5 is the zoom-out). Sync check: 230 timed
cues, 0 failures, 27 exempt. Full table: out/qa/sync.md.
Sync check: 230 timed cues, 0 failures, 27 exempt (scene structure).

| scene | cue | word | word at (s) | action at (s) | offset | result |
|---|---|---|---|---|---|---|
| s1 | diagram: lslam | - | - | -1.20 | - | exempt: hook: the card is built on frame 1 |
| s1 | diagram: rslam | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | text: A CONTAINER | container. | 0.74 | 0.74 | +0.00 | ok |
| s1 | text: A VIRTUAL MACHINE | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | text: WHAT'S THE DIFFERENCE? | What's | 3.17 | 3.17 | +0.00 | ok |
| s1 | Stick: point-left -> L:label | container. | 0.74 | 0.64 | -0.10 | ok |
| s1 | Stick: hop | This #2 | 1.54 | 1.44 | -0.10 | ok |
| s1 | Stick: point-right -> R:label | virtual | 2.06 | 1.96 | -0.10 | ok |
| s1 | Stick: think | What's | 3.17 | 3.12 | -0.05 | ok |
| s1 | sound: score:sec:pulse | - | - | 0.00 | - | exempt: music starts |
| s1 | sound: pen | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | sound: pop | container. | 0.74 | 0.74 | +0.00 | ok |
| s1 | sound: pop | virtual | 2.06 | 2.06 | +0.00 | ok |
| s1 | sound: hmm | What's | 3.17 | 3.17 | +0.00 | ok |
| s1 | sound: transition | - | - | 4.32 | - | exempt: transition out |
| s2 | diagram: full | full | 1.60 | 1.60 | +0.00 | ok |
| s2 | diagram: virtual | own | 3.55 | 3.55 | +0.00 | ok |
| s2 | diagram: shares | shares | 5.13 | 5.13 | +0.00 | ok |
| s2 | diagram: seconds | starts | 7.54 | 7.54 | +0.00 | ok |
| s2 | diagram: note | kernel. | 3.79 | 3.79 | +0.00 | ok |
| s2 | diagram: note_end | starts | 7.54 | 7.45 | -0.10 | ok |
| s2 | text: FULL OPERATING SYSTEM | full | 1.60 | 1.60 | +0.00 | ok |
| s2 | text: ITS OWN KERNEL | own | 3.55 | 3.55 | +0.00 | ok |
| s2 | text: SHARES THE HOST'S KERNEL | shares | 5.13 | 5.13 | +0.00 | ok |
| s2 | text: LIGHTER | lighter | 6.91 | 6.91 | +0.00 | ok |
| s2 | text: STARTS IN SECONDS | starts | 7.54 | 7.54 | +0.00 | ok |
| s2 | Stick: explain-pointer -> R:guestos | full | 1.60 | 1.50 | -0.10 | ok |
| s2 | Stick: explain-pointer -> R:guestos | own | 3.55 | 3.45 | -0.10 | ok |
| s2 | Stick: hop | container | 4.61 | 4.51 | -0.10 | ok |
| s2 | Stick: aha | shares | 5.13 | 5.08 | -0.05 | ok |
| s2 | Stick: explain-pointer -> L:kernel | kernel, | 3.79 | 3.69 | -0.10 | ok |
| s2 | Stick: explain-pointer -> L:watch | starts | 7.54 | 7.45 | -0.10 | ok |
| s2 | sound: pop | full | 1.60 | 1.60 | +0.00 | ok |
| s2 | sound: pop | own | 3.55 | 3.55 | +0.00 | ok |
| s2 | sound: pop | shares | 5.13 | 5.13 | +0.00 | ok |
| s2 | sound: pop | lighter | 6.91 | 6.91 | +0.00 | ok |
| s2 | sound: pop | starts | 7.54 | 7.54 | +0.00 | ok |
| s2 | sound: ding | shares | 5.13 | 5.13 | +0.00 | ok |
| s2 | sound: highlight | - | - | 8.20 | - | exempt: end-of-scene highlight |
| s2 | sound: tear | - | - | 8.53 | - | exempt: transition out |
| s2 | 3D: guest OS dissolves | shares | 5.13 | 5.13 | -0.00 | ok |
| s2 | 3D: kernel glows | kernel, | 3.79 | 3.80 | +0.01 | ok |
| s3 | diagram: lslam | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | diagram: rslam | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | text: DOCKER | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | text: KUBERNETES | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | text: WHAT'S THE DIFFERENCE? | What's | 2.88 | 2.88 | +0.00 | ok |
| s3 | Stick: point-left -> L:label | Docker. | 0.70 | 0.60 | -0.10 | ok |
| s3 | Stick: hop | This #2 | 1.40 | 1.30 | -0.10 | ok |
| s3 | Stick: point-right -> R:label | Kubernetes. | 1.90 | 1.80 | -0.10 | ok |
| s3 | Stick: think | What's | 2.88 | 2.83 | -0.05 | ok |
| s3 | sound: pen | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | sound: pen | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | sound: pop | Docker. | 0.70 | 0.70 | +0.00 | ok |
| s3 | sound: pop | Kubernetes. | 1.90 | 1.90 | +0.00 | ok |
| s3 | sound: hmm | What's | 2.88 | 2.88 | +0.00 | ok |
| s3 | sound: transition | - | - | 4.32 | - | exempt: transition out |
| s3 | J-cut: tear in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s4 | diagram: builds | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | diagram: runs | runs | 1.14 | 1.14 | +0.00 | ok |
| s4 | diagram: scheduling | scheduling, | 4.97 | 4.97 | +0.00 | ok |
| s4 | diagram: scaling | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | diagram: restarting | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | text: BUILDS AND RUNS | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | text: MANY MACHINES | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | text: SCHEDULING | scheduling, | 4.97 | 4.97 | +0.00 | ok |
| s4 | text: SCALING | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | text: RESTARTING | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | Stick: hop | Docker | 0.13 | 0.15 | +0.02 | ok |
| s4 | Stick: explain-pointer -> L:image | builds | 0.52 | 0.42 | -0.10 | ok |
| s4 | Stick: explain-pointer -> L:machine | runs | 1.14 | 1.04 | -0.10 | ok |
| s4 | Stick: hop | Kubernetes | 2.33 | 2.23 | -0.10 | ok |
| s4 | Stick: aha | many | 3.99 | 3.94 | -0.05 | ok |
| s4 | Stick: explain-pointer -> R:nodes | scheduling, | 4.97 | 4.87 | -0.10 | ok |
| s4 | Stick: explain-pointer -> R:counter | scaling | 5.77 | 5.67 | -0.10 | ok |
| s4 | Stick: explain-pointer -> R:fail | restarting | 6.48 | 6.38 | -0.10 | ok |
| s4 | sound: pop | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | sound: pop | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | sound: pop | scheduling, | 4.97 | 4.97 | +0.00 | ok |
| s4 | sound: pop | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | sound: pop | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | sound: ding | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | sound: highlight | - | - | 8.04 | - | exempt: end-of-scene highlight |
| s4 | sound: flip | - | - | 8.37 | - | exempt: transition out |
| s4 | 3D label: One machine | builds | 0.52 | 0.52 | +0.00 | ok |
| s4 | 3D label: Five nodes | many | 3.99 | 3.99 | +0.00 | ok |
| s4 | 3D label: Replicas: 3 to 5 | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | 3D label: Node down: pod moved | restarting | 6.48 | 6.48 | +0.00 | ok |
| s4 | 3D: container pops | builds | 0.52 | 0.53 | +0.01 | ok |
| s4 | 3D: container pops | runs | 1.14 | 1.13 | -0.00 | ok |
| s4 | 3D: container pops | containers. | 1.42 | 1.43 | +0.02 | ok |
| s4 | 3D: camera pulls back | Kubernetes | 2.33 | 2.23 | -0.09 | ok |
| s4 | 3D: pods scheduled | scheduling, | 4.97 | 4.97 | -0.01 | ok |
| s4 | 3D: replicas 3 to 5 | scaling | 5.77 | 5.77 | +0.00 | ok |
| s4 | 3D: node fails | restarting | 6.48 | 6.47 | -0.02 | ok |
| s5 | diagram: lslam | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | diagram: rslam | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | text: VERTICAL SCALING | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | text: HORIZONTAL SCALING | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | text: WHAT'S THE DIFFERENCE? | What's | 3.71 | 3.71 | +0.00 | ok |
| s5 | Stick: point-left -> L:label | vertical | 0.67 | 0.57 | -0.10 | ok |
| s5 | Stick: hop | This #2 | 1.89 | 1.79 | -0.10 | ok |
| s5 | Stick: point-right -> R:label | horizontal | 2.34 | 2.24 | -0.10 | ok |
| s5 | Stick: think | What's | 3.71 | 3.66 | -0.05 | ok |
| s5 | sound: pen | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | sound: pen | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | sound: pop | vertical | 0.67 | 0.67 | +0.00 | ok |
| s5 | sound: pop | horizontal | 2.34 | 2.34 | +0.00 | ok |
| s5 | sound: hmm | What's | 3.71 | 3.71 | +0.00 | ok |
| s5 | sound: transition | - | - | 5.16 | - | exempt: transition out |
| s5 | J-cut: flip in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s6 | diagram: CPU | CPU | 2.17 | 2.17 | +0.00 | ok |
| s6 | diagram: adds | adds | 4.12 | 4.12 | +0.00 | ok |
| s6 | diagram: ceiling | ceiling. | 6.34 | 6.34 | +0.00 | ok |
| s6 | diagram: load | load | 8.74 | 8.74 | +0.00 | ok |
| s6 | text: MORE CPU AND MEMORY | more | 1.84 | 1.84 | +0.00 | ok |
| s6 | text: ADDS MORE SERVERS | adds | 4.12 | 4.12 | +0.00 | ok |
| s6 | text: HITS A CEILING | hits | 5.96 | 5.96 | +0.00 | ok |
| s6 | text: USUALLY A LOAD BALANCER | needs | 8.23 | 8.23 | +0.00 | ok |
| s6 | Stick: hop | Vertical | 0.13 | 0.15 | +0.02 | ok |
| s6 | Stick: explain-pointer -> L:bars | CPU | 2.17 | 2.02 | -0.15 | ok |
| s6 | Stick: hop | Horizontal | 3.48 | 3.38 | -0.10 | ok |
| s6 | Stick: explain-pointer -> R:servers | adds | 4.12 | 4.02 | -0.10 | ok |
| s6 | Stick: aha | hits | 5.96 | 5.86 | -0.10 | ok |
| s6 | Stick: explain-pointer -> R:lb | load | 8.74 | 8.59 | -0.15 | ok |
| s6 | sound: pop | more | 1.84 | 1.84 | +0.00 | ok |
| s6 | sound: pop | adds | 4.12 | 4.12 | +0.00 | ok |
| s6 | sound: pop | hits | 5.96 | 5.96 | +0.00 | ok |
| s6 | sound: pop | needs | 8.23 | 8.23 | +0.00 | ok |
| s6 | sound: ding | hits | 5.96 | 5.96 | +0.00 | ok |
| s6 | sound: highlight | - | - | 9.32 | - | exempt: end-of-scene highlight |
| s7 | diagram: lslam | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | diagram: rslam | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | text: A LOAD BALANCER | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | text: AN API GATEWAY | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | text: WHAT'S THE DIFFERENCE? | What's | 3.73 | 3.73 | +0.00 | ok |
| s7 | Stick: point-left -> L:label | load | 0.78 | 0.68 | -0.10 | ok |
| s7 | Stick: hop | This #2 | 1.84 | 1.74 | -0.10 | ok |
| s7 | Stick: point-right -> R:label | API | 2.57 | 2.47 | -0.10 | ok |
| s7 | Stick: think | What's | 3.73 | 3.68 | -0.05 | ok |
| s7 | sound: pen | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | sound: pen | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | sound: pop | load | 0.78 | 0.78 | +0.00 | ok |
| s7 | sound: pop | API | 2.57 | 2.57 | +0.00 | ok |
| s7 | sound: hmm | What's | 3.73 | 3.73 | +0.00 | ok |
| s7 | sound: transition | - | - | 5.18 | - | exempt: transition out |
| s8 | diagram: front | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | diagram: authentication | authentication, | 5.73 | 5.73 | +0.00 | ok |
| s8 | diagram: rate | rate | 6.75 | 6.75 | +0.00 | ok |
| s8 | diagram: routing | routing | 7.85 | 7.85 | +0.00 | ok |
| s8 | text: SPREADS TRAFFIC | spreads | 0.97 | 0.97 | +0.00 | ok |
| s8 | text: THE FRONT DOOR | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | text: AUTHENTICATION | authentication, | 5.73 | 5.73 | +0.00 | ok |
| s8 | text: RATE LIMITS | rate | 6.75 | 6.75 | +0.00 | ok |
| s8 | text: ROUTING | routing | 7.85 | 7.85 | +0.00 | ok |
| s8 | Stick: hop | A | 0.13 | 0.15 | +0.02 | ok |
| s8 | Stick: explain-pointer -> L:servers | spreads | 0.97 | 0.87 | -0.10 | ok |
| s8 | Stick: hop | gateway | 3.00 | 2.90 | -0.10 | ok |
| s8 | Stick: aha | front | 3.91 | 3.86 | -0.05 | ok |
| s8 | Stick: explain-pointer -> R:key | authentication, | 5.73 | 5.63 | -0.10 | ok |
| s8 | Stick: explain-pointer -> R:gauge | rate | 6.75 | 6.65 | -0.10 | ok |
| s8 | Stick: explain-pointer -> R:routes | routing | 7.85 | 7.75 | -0.10 | ok |
| s8 | sound: pop | spreads | 0.97 | 0.97 | +0.00 | ok |
| s8 | sound: pop | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | sound: pop | authentication, | 5.73 | 5.73 | +0.00 | ok |
| s8 | sound: pop | rate | 6.75 | 6.75 | +0.00 | ok |
| s8 | sound: pop | routing | 7.85 | 7.85 | +0.00 | ok |
| s8 | sound: ding | front | 3.91 | 3.91 | +0.00 | ok |
| s8 | sound: highlight | - | - | 9.29 | - | exempt: end-of-scene highlight |
| s8 | sound: splat | - | - | 9.62 | - | exempt: transition out |
| s9 | diagram: lslam | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | diagram: rslam | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | text: AUTHENTICATION | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | text: AUTHORIZATION | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | text: WHAT'S THE DIFFERENCE? | What's | 3.60 | 3.60 | +0.00 | ok |
| s9 | Stick: point-left -> L:label | authentication. | 0.72 | 0.62 | -0.10 | ok |
| s9 | Stick: hop | This #2 | 1.91 | 1.81 | -0.10 | ok |
| s9 | Stick: point-right -> R:label | authorization. | 2.43 | 2.33 | -0.10 | ok |
| s9 | Stick: think | What's | 3.60 | 3.55 | -0.05 | ok |
| s9 | sound: pen | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | sound: pen | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | sound: pop | authentication. | 0.72 | 0.72 | +0.00 | ok |
| s9 | sound: pop | authorization. | 2.43 | 2.43 | +0.00 | ok |
| s9 | sound: hmm | What's | 3.60 | 3.60 | +0.00 | ok |
| s9 | sound: transition | - | - | 5.05 | - | exempt: transition out |
| s9 | J-cut: splat in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s10 | diagram: who | who | 1.20 | 1.20 | +0.00 | ok |
| s10 | diagram: allowed | allowed | 3.76 | 3.76 | +0.00 | ok |
| s10 | diagram: identity | identity. | 5.45 | 5.45 | +0.00 | ok |
| s10 | diagram: permissions | permissions. | 7.05 | 7.05 | +0.00 | ok |
| s10 | text: WHO YOU ARE | who | 1.20 | 1.20 | +0.00 | ok |
| s10 | text: WHAT YOU'RE ALLOWED | what | 3.17 | 3.17 | +0.00 | ok |
| s10 | text: CHECKS IDENTITY | checks | 5.05 | 5.05 | +0.00 | ok |
| s10 | text: CHECKS PERMISSIONS | checks #2 | 6.73 | 6.73 | +0.00 | ok |
| s10 | Stick: hop | Authentication | 0.13 | 0.15 | +0.02 | ok |
| s10 | Stick: explain-pointer -> L:scanner | asks | 0.93 | 0.83 | -0.10 | ok |
| s10 | Stick: hop | Authorization | 2.16 | 2.06 | -0.10 | ok |
| s10 | Stick: explain-pointer -> R:locked | asks #2 | 2.90 | 2.80 | -0.10 | ok |
| s10 | Stick: aha | One | 4.82 | 4.77 | -0.05 | ok |
| s10 | sound: pop | who | 1.20 | 1.20 | +0.00 | ok |
| s10 | sound: pop | what | 3.17 | 3.17 | +0.00 | ok |
| s10 | sound: pop | checks | 5.05 | 5.05 | +0.00 | ok |
| s10 | sound: pop | checks #2 | 6.73 | 6.73 | +0.00 | ok |
| s10 | sound: ding | One | 4.82 | 4.82 | +0.00 | ok |
| s10 | sound: highlight | - | - | 7.29 | - | exempt: end-of-scene highlight |
| s10 | sound: transition | - | - | 7.68 | - | exempt: transition out |
| s11 | diagram: lslam | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | diagram: rslam | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | text: LATENCY | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | text: THROUGHPUT | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | text: WHAT'S THE DIFFERENCE? | What's | 2.77 | 2.77 | +0.00 | ok |
| s11 | Stick: point-left -> L:label | latency. | 0.74 | 0.64 | -0.10 | ok |
| s11 | Stick: hop | This #2 | 1.55 | 1.45 | -0.10 | ok |
| s11 | Stick: point-right -> R:label | throughput. | 1.95 | 1.85 | -0.10 | ok |
| s11 | Stick: think | What's | 2.77 | 2.72 | -0.05 | ok |
| s11 | sound: pen | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | sound: pen | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | sound: pop | latency. | 0.74 | 0.74 | +0.00 | ok |
| s11 | sound: pop | throughput. | 1.95 | 1.95 | +0.00 | ok |
| s11 | sound: hmm | What's | 2.77 | 2.77 | +0.00 | ok |
| s11 | sound: transition | - | - | 4.22 | - | exempt: transition out |
| s11 | J-cut: whip in covers the picture until 0.30 | This | 0.23 | 0.30 | +0.07 | ok |
| s12 | diagram: other | other | 7.47 | 7.47 | +0.00 | ok |
| s12 | text: HOW LONG IT TAKES | how | 0.84 | 0.84 | +0.00 | ok |
| s12 | text: REQUESTS PER SECOND | how #2 | 3.60 | 3.60 | +0.00 | ok |
| s12 | text: TRIP TIME | trip | 6.39 | 6.39 | +0.00 | ok |
| s12 | text: CARS GET THROUGH | cars | 8.37 | 8.37 | +0.00 | ok |
| s12 | Stick: hop | Latency | 0.13 | 0.15 | +0.02 | ok |
| s12 | Stick: explain-pointer -> L:watch | how | 0.84 | 0.74 | -0.10 | ok |
| s12 | Stick: hop | Throughput | 2.88 | 2.78 | -0.10 | ok |
| s12 | Stick: explain-pointer -> R:meter | many | 3.81 | 3.71 | -0.10 | ok |
| s12 | Stick: aha | trip | 6.39 | 6.34 | -0.05 | ok |
| s12 | Stick: explain-pointer -> R:lanes | other | 7.47 | 7.37 | -0.10 | ok |
| s12 | sound: pop | how | 0.84 | 0.84 | +0.00 | ok |
| s12 | sound: pop | how #2 | 3.60 | 3.60 | +0.00 | ok |
| s12 | sound: pop | trip | 6.39 | 6.39 | +0.00 | ok |
| s12 | sound: pop | cars | 8.37 | 8.37 | +0.00 | ok |
| s12 | sound: ding | trip | 6.39 | 6.39 | +0.00 | ok |
| s12 | sound: highlight | - | - | 8.90 | - | exempt: end-of-scene highlight |
| s12 | sound: transition | - | - | 9.29 | - | exempt: transition out |
| s13 | diagram: grid | - | - | -0.25 | - | exempt: close: the grid opens with the scene |
| s13 | diagram: save | Save | 5.15 | 5.15 | +0.00 | ok |
| s13 | text: SAVE THIS | Save | 5.15 | 5.15 | +0.00 | ok |
| s13 | text: WHICH PAIR NEXT? | which | 6.46 | 6.46 | +0.00 | ok |
| s13 | Stick: explain | Six | 1.86 | 1.76 | -0.10 | ok |
| s13 | Stick: thumbs-up | Save | 5.15 | 5.05 | -0.10 | ok |
| s13 | sound: pop | - | - | 0.02 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.04 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.13 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.22 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.31 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: pop | - | - | 0.40 | - | exempt: close: grid pops as the scene opens |
| s13 | sound: ding | Save | 5.15 | 5.15 | +0.00 | ok |
| s13 | sound: pop | which | 6.46 | 6.46 | +0.00 | ok |
| s13 | sound: score:sec:end | - | - | 7.75 | - | exempt: music ending |
| s13 | J-cut: zoom in covers the picture until 0.30 | From | 0.23 | 0.30 | +0.07 | ok |
| all | music section changes lead the cut by 0.15 s | - | - | - | -0.15 | ok |

## Pass 8 (2026-12-11): final 1080p exports

Studio restarted with today's code; the stale clip (rendered by the 00:13 process) was deleted and produce re-run.

| # | Problem | Fix |
|---|---|---|
| 40 | P1 stopwatches appeared 0.4 s before "starts", over the kernel note; "Boots a full OS" touched the VM slab | Watches on "starts"; label left of its dial |
| 41 | Caption source line left out the IETF (RFC 6585 is cited) | "...AWS, OWASP and the IETF, plus Google's SRE book." |

Final gate: all checks passed for both videos (1080x1920, 30 fps, 97.0 s content for a 95 s target, no black,
frozen, silent or empty frames, peak -1.3 dB, narrated end slides, same content). Instagram Reel 20.9 MB, YouTube
Short 21.0 MB (105.9 s). Sync check: 230 timed cues, 0 failures. Frames from the export confirm the kernel note,
the identity/permission checks, the P6 tagline and both end slides. Cover and thumbnail: cover.py (hook frame,
Stick thinking, "DevOps edition #1", TechHub / Tech with Laiba). Texts proofread: no emojis, wording follows the
narration, YouTube title 52 characters, 5 hashtags with #Shorts.

<!-- e2e-sync:start -->
## End-to-end sync (rendered MP4)

End-to-end sync check on `preview_s1_s2_s3_s4.mp4` (s1, s2, s3, s4): 51 visual cues, 5 failures.
Audio offset introduced by the export (decoded track vs the narration placed by the scenes, cross-correlation): +0.0 ms. Words timed in the decoded track: 65/65 measured (* = interpolated).
Rule: the moment the viewer sees the action land (found in the decoded frames) minus the spoken word's start (found in the decoded audio) is within -0.10..+0.05 s (+-half a frame at 30 fps).

| scene | cue | word | word at (s) | starts (s) | lands, planned (s) | lands, in the video (s) | land - word | measured by | result |
|---|---|---|---|---|---|---|---|---|---|
| s1 | diagram: rslam | virtual | 2.45 | 2.11 | 2.43 | 2.43 | -0.02 | video frame matches the landed image (min diff 6.1) | ok |
| s1 | text: A CONTAINER | container. | 1.05 | 0.75 | 1.02 | 1.00 | -0.05 | video frame matches the landed image (min diff 11.3) | ok |
| s1 | text: A VIRTUAL MACHINE | virtual | 2.45 | 2.16 | 2.43 | 2.43 | -0.02 | video frame matches the landed image (min diff 8.4) | ok |
| s1 | text: WHAT'S THE DIFFERENCE? | What's | 3.58 | 3.44 | 3.71 | 3.70 | +0.12 | video frame matches the landed image (min diff 10.2) | FAIL (allowed -0.10..+0.05) |
| s1 | Stick: point-left -> L:label | container. | 1.05 | 0.64 | 1.01 | 1.00 | -0.05 | video frame matches the landed image (min diff 11.7) | ok |
| s1 | Stick: hop | This #2 | 1.81 | 1.43 | 1.79 | 1.80 | -0.01 | video frame matches the landed image (min diff 23.8) | ok |
| s1 | Stick: point-right -> R:label | virtual | 2.45 | 2.16 | 2.43 | 2.43 | -0.02 | video frame matches the landed image (min diff 8.7) | ok |
| s1 | Stick: think | What's | 3.58 | 3.60 | 3.71 | 3.70 | +0.12 | video frame matches the landed image (min diff 11.7) | FAIL (allowed -0.10..+0.05) |
| s2 | diagram: full | full | 6.16 | 5.97 | 6.15 | 6.13 | -0.03 | video frame matches the landed image (min diff 18.5) | ok |
| s2 | diagram: virtual | own | 7.96 | 7.75 | 7.93 | 7.93 | -0.03 | video frame matches the landed image (min diff 7.3) | ok |
| s2 | diagram: shares | shares | 9.09 | 8.84 | 9.09 | 9.10 | +0.01 | video frame matches the landed image (min diff 7.8) | ok |
| s2 | diagram: seconds | starts | 12.39 | 12.13 | 12.35 | 12.33 | -0.06 | video frame matches the landed image (min diff 15.0) | ok |
| s2 | diagram: note | kernel. | 8.10 | 7.92 | 8.05 | 8.03 | -0.07 | video frame matches the landed image (min diff 5.4) | ok |
| s2 | diagram: note_end | starts | 12.39 | 12.35 | 12.35 | 12.33 | -0.06 | video frame matches the landed image (min diff 18.6) | ok |
| s2 | text: FULL OPERATING SYSTEM | full | 6.16 | 5.88 | 6.15 | 6.13 | -0.03 | video frame matches the landed image (min diff 15.7) | ok |
| s2 | text: ITS OWN KERNEL | own | 7.96 | 7.66 | 7.93 | 7.93 | -0.03 | video frame matches the landed image (min diff 7.2) | ok |
| s2 | text: SHARES THE HOST'S KERNEL | shares | 9.09 | 8.82 | 9.09 | 9.10 | +0.01 | video frame matches the landed image (min diff 7.8) | ok |
| s2 | text: LIGHTER | lighter | 11.55 | 11.26 | 11.53 | 11.53 | -0.02 | video frame matches the landed image (min diff 5.6) | ok |
| s2 | text: STARTS IN SECONDS | starts | 12.39 | 12.08 | 12.35 | 12.33 | -0.06 | video frame matches the landed image (min diff 14.9) | ok |
| s2 | Stick: explain-pointer -> R:guestos | full | 6.16 | 5.90 | 6.15 | 6.13 | -0.03 | video frame matches the landed image (min diff 16.2) | ok |
| s2 | Stick: explain-pointer -> R:guestos | own | 7.96 | 7.68 | 7.93 | 7.93 | -0.03 | video frame matches the landed image (min diff 7.3) | ok |
| s2 | Stick: hop | container | 8.81 | 8.43 | 8.79 | 8.80 | -0.01 | video frame matches the landed image (min diff 15.3) | ok |
| s2 | Stick: aha | shares | 9.09 | 8.97 | 9.09 | 9.10 | +0.01 | video frame matches the landed image (min diff 8.7) | ok |
| s2 | Stick: explain-pointer -> L:kernel | kernel, #2 | 10.25 | 9.98 | 10.23 | 10.23 | -0.02 | video frame matches the landed image (min diff 16.0) | ok |
| s2 | Stick: explain-pointer -> L:watch | starts | 12.39 | 11.76 | 12.34 | 12.33 | -0.06 | video frame matches the landed image (min diff 8.5) | ok |
| s3 | diagram: lslam | Docker. | 14.84 | 14.49 | 14.81 | 14.80 | -0.04 | video frame matches the landed image (min diff 4.3) | ok |
| s3 | diagram: rslam | Kubernetes. | 16.27 | 15.92 | 16.24 | 16.23 | -0.03 | video frame matches the landed image (min diff 6.2) | ok |
| s3 | text: DOCKER | Docker. | 14.84 | 14.54 | 14.81 | 14.80 | -0.04 | video frame matches the landed image (min diff 6.6) | ok |
| s3 | text: KUBERNETES | Kubernetes. | 16.27 | 15.97 | 16.24 | 16.23 | -0.03 | video frame matches the landed image (min diff 8.8) | ok |
| s3 | text: WHAT'S THE DIFFERENCE? | What's | 17.18 | 16.89 | 17.16 | 17.17 | -0.02 | video frame matches the landed image (min diff 9.4) | ok |
| s3 | Stick: point-left -> L:label | Docker. | 14.84 | 14.43 | 14.81 | 14.80 | -0.04 | video frame matches the landed image (min diff 4.4) | ok |
| s3 | Stick: hop | This #2 | 15.63 | 15.24 | 15.60 | 15.63 | +0.01 | video frame matches the landed image (min diff 32.8) | ok |
| s3 | Stick: point-right -> R:label | Kubernetes. | 16.27 | 15.85 | 16.24 | 16.23 | -0.03 | video frame matches the landed image (min diff 6.2) | ok |
| s3 | Stick: think | What's | 17.18 | 17.04 | 17.16 | 17.17 | -0.02 | video frame matches the landed image (min diff 10.5) | ok |
| s4 | diagram: builds | builds | 19.32 | 19.14 | 19.26 | 19.27 | -0.05 | video frame matches the landed image (min diff 7.2) | ok |
| s4 | diagram: runs | runs | 20.22 | 19.73 | 20.20 | 20.20 | -0.02 | video frame matches the landed image (min diff 5.4) | ok |
| s4 | diagram: scheduling | scheduling, | 24.51 | 24.22 | 24.67 | 24.67 | +0.16 | video frame matches the landed image (min diff 4.9) | FAIL (allowed -0.10..+0.05) |
| s4 | diagram: scaling | scaling | 25.49 | 24.88 | 25.47 | 25.47 | -0.02 | video frame matches the landed image (min diff 5.2) | ok |
| s4 | diagram: restarting | restarting | 26.19 | 25.65 | 26.17 | 26.17 | -0.02 | video frame matches the landed image (min diff 5.2) | ok |
| s4 | text: BUILDS AND RUNS | builds | 19.32 | 18.99 | 19.26 | 19.27 | -0.05 | video frame matches the landed image (min diff 6.6) | ok |
| s4 | text: MANY MACHINES | many | 23.07 | 22.72 | 22.99 | 22.97 | -0.10 | video frame matches the landed image (min diff 15.3) | ok |
| s4 | text: SCHEDULING | scheduling, | 24.51 | 24.40 | 24.67 | 24.67 | +0.16 | video frame matches the landed image (min diff 5.0) | FAIL (allowed -0.10..+0.05) |
| s4 | text: SCALING | scaling | 25.49 | 25.20 | 25.47 | 25.47 | -0.02 | video frame matches the landed image (min diff 5.5) | ok |
| s4 | text: RESTARTING | restarting | 26.19 | 25.90 | 26.17 | 26.17 | -0.02 | video frame matches the landed image (min diff 5.2) | ok |
| s4 | Stick: explain-pointer -> L:image | builds | 19.32 | 19.02 | 19.26 | 19.27 | -0.05 | video frame matches the landed image (min diff 6.7) | ok |
| s4 | Stick: explain-pointer -> L:machine | runs | 20.22 | 19.96 | 20.21 | 20.20 | -0.02 | video frame matches the landed image (min diff 9.5) | ok |
| s4 | Stick: hop | Kubernetes | 21.43 | 21.05 | 21.41 | 21.43 | +0.00 | video frame matches the landed image (min diff 20.3) | ok |
| s4 | Stick: aha | many | 23.07 | 22.87 | 22.99 | 23.00 | -0.07 | video frame matches the landed image (min diff 17.2) | ok |
| s4 | Stick: explain-pointer -> R:nodes | scheduling, | 24.51 | 24.42 | 24.67 | 24.67 | +0.16 | video frame matches the landed image (min diff 5.1) | FAIL (allowed -0.10..+0.05) |
| s4 | Stick: explain-pointer -> R:counter | scaling | 25.49 | 25.47 | 25.47 | 25.47 | -0.02 | video frame matches the landed image (min diff 7.8) | ok |
| s4 | Stick: explain-pointer -> R:fail | restarting | 26.19 | 25.62 | 26.18 | 26.17 | -0.02 | video frame matches the landed image (min diff 6.8) | ok |
<!-- e2e-sync:end -->
