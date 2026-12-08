# QA report: What's the difference? #1 (in progress)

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

Still to do: re-run `qa.py` after fixes 6-7 and review all sheets again; text proofread of cover, thumbnail, captions, youtube.txt (not written yet); audio pass (narration vs script, playback); intro first frames after tear/flip show Stick on an empty page for ~4 frames (transition, accepted unless the owner objects).
