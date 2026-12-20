"""Rattle short: script with claim ids (G1, 2026-12-20). Spoken form: x86 = "x eighty-six"; "AnTT" is never spoken (on screen only)."""
LINES = [
 ("s1", "Hook", [("Anthropic just released its own programming language.", ["c1"]), ("It's called Rattle.", ["c1"])]),
 ("s2", "Problem", [("AI writes more and more of our code.", ["c5"]), ("So who checks it?", []), ("Reading all of it by hand doesn't scale.", [])]),
 ("s3", "What it is", [("Here's how it works: Rattle looks like Rust.", ["c2"]),
                       ("But every function carries a contract: what it needs, and what it promises.", ["c3"]),
                       ("A proof checker then verifies the code keeps that promise, all the way down to the x eighty-six machine code your processor runs.", ["c4"])]),
 ("s4", "Why AI", [("It's built for a world where AI writes most code.", ["c5"]),
                   ("It even ships skills, so coding models can help write the code and its proofs.", ["c6"])]),
 ("s5", "Speed", [("And it aims for incremental builds, from edit to binary, in under a tenth of a second.", ["c7"])]),
 ("s6", "The catch", [("The catch: it's a research preview.", ["c8"]),
                      ("Not maintained, not security audited, x eighty-six Linux only, and not for production.", ["c8"])]),
 ("s7", "Question", [("Would you trust AI-written code if it came with a proof?", [])]),
]
