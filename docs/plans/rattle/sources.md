# Sources: Rattle short (checked 2026-12-20 against the PRIMARY repo)

Primary: https://github.com/anthropics/rattle (README.md, rattle/README.md, rattle/docs/GUIDE.md, skills/). Read 2026-12-20.
The brief says the repo path docs/GUIDE.md; the real path is rattle/docs/GUIDE.md. Everything else in the brief held, with the wording fixes below.

| id | claim | primary evidence |
|---|---|---|
| c1 | Published by Anthropic on GitHub, 17 Dec 2026, "Initial release", Apache 2.0 | GitHub API: repo created 2026-12-17T15:10Z; the only commit "Initial release" 2026-12-17T18:59Z; license Apache-2.0; README footer "Copyright 2026 Anthropic PBC" |
| c2 | Rust-like, dependently typed | README: "Rattle is a Rust-like, dependently-typed language" |
| c3 | Each function has a contract (requires = what callers must prove, ensures = what it guarantees) | GUIDE: "`requires { P }` Each verified caller must prove `P`." / "`ensures { Q }` `Q` holds if the function returns." |
| c4 | Proofs checked by AnTT down to the executable's x86 bytes, against a formal model of x86 and Linux | README: "end-to-end verification ... all the way down to their executable's bytes running on the target processor"; "contracts ... expressed in AnTT"; "x86-model/: A formal model of x86 processors and Linux processes". Footnote (on the sources card): "Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved." |
| c5 | Motivation: formal verification matters when LLMs write most code; smarter models can help with proofs | README: "We believe formal verification of programs is a critical technology for enabling the correct and secure development of software when LLMs write most code." / "smarter models can assist with mechanizing the proofs" |
| c6 | Ships two Agent Skills: rattle and antt | README: "give it the two skills. They follow the Agent Skills format"; skills/ folder lists `antt`, `rattle` (GitHub API) |
| c7 | Speed is a GOAL: <100 ms edit-to-binary in incremental mode | README: "Rattle aims for 10x faster debug builds than Rust and fast incremental builds, with less than 100ms from an edit to a binary in incremental mode." (Script says "aims for ... under a tenth of a second"; the brief's "~100 ms / debug" is corrected: the 100 ms is incremental, "debug" belongs to the separate 10x goal.) |
| c8 | Research preview, not maintained, not security audited, x86-64 Linux only, not for production; frontend (source -> MIR) is trusted | README: "Research preview. Not maintained and not accepting contributions."; "not security audited"; "Please do not use either for production use cases."; rattle/README: "Rattle only supports x86-64 Linux"; "the frontend's compilation of Rattle source to MIR is trusted" |

## Code sample (Apache 2.0, repo README, `Vec::at`)
Used verbatim on the code card; sources card credits "Apache-2.0, anthropics/rattle".

Reception (secondary): none used; nothing in the script depends on it.

## Wording decisions
- "The proof ... down to the machine code" is the repo's stated goal. The proofs end at a model of x86/Linux (tested, not proved); the on-screen chain shows "x86 model" and the footnote says so.
- The proof chain on screen: Rattle code (trusted frontend, amber) -> MIR (the intermediate representation) -> x86 machine code -> CPU.
- AnTT is on screen only, never spoken.
