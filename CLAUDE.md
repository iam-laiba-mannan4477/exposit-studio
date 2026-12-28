# Claude Code

Read and follow AGENTS.md in this folder. It explains how to answer Exposit role tasks (the agent bridge) and how to work on the code.

## Standing rule: commit and push after every change

`docker` is the main working branch: commit there and push to `origin/docker`.
See "Commit and push after every change" in AGENTS.md. It applies in every session.

## Standing rule: two exports per production

See "Two exports per production" in AGENTS.md. Every production exports an Instagram Reel and a YouTube Short with
identical content; only the end slide differs.

## Standing rule: click-worthy thumbnails and covers

See "Thumbnails and covers" (section 7) in AGENTS.md. Every video (long-form, Shorts, Instagram) uses
`exposit/render/thumbs.py`.
