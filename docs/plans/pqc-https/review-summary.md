# Review summary: Is HTTPS dying? Is RSA dead? (PQC Reel, p7d3d7219a3)

Sources were checked on 2026-12-06. Claim ids match `script.json`, `research.json` and `sources.md`.

## Final script (10 lines, one per scene)

1. **S1 Hook:** "Is quantum computing killing HTTPS and RSA? Half of that is wrong." [c1, c3]
2. **S2 Not going anywhere:** "HTTPS isn't going anywhere. What's changing is how it agrees on a secret key." [c1, c8]
3. **S3 The threat:** "Today that uses elliptic curves, and many certificates use RSA. A big enough quantum computer could break both." [c2]
4. **S4 Not yet:** "No quantum computer has factored RSA-2048. But estimates fell from twenty million qubits to under a hundred thousand." [c3, c4]
5. **S5 Harvest now:** "And traffic recorded today can be decrypted later. That's why the fix starts now." [c5]
6. **S6 The fix:** "The fix isn't quantum encryption. It's post-quantum maths, ML-KEM, paired with the old key exchange. You're protected by both." [c6, c7, c8]
7. **S7 Already live:** "It's already live: Cloudflare says seventy-three percent of human connections are post-quantum." [c9]
8. **S8 Deadlines:** "So is RSA dead? Not yet. NIST deprecates it after 2030, and disallows it after 2035." [c10]
9. **S9 This week:** "This week, the NSA said speed up, while U.S. agencies said: no immediate, widespread threat. HTTPS stays. Its locks are being changed." [c11, c12, c1, c13]
10. **S10 Summary:** "The whole migration, on one page. Save it." [no claim]

### Claim ids

| id | Claim | Confidence |
|---|---|---|
| c1 | HTTPS is not being replaced. TLS key establishment (later signatures) moves to post-quantum algorithms, deployed in TLS 1.3 as hybrid key agreement (RFC 10024; NIST IR 8547). | high |
| c2 | RSA and elliptic-curve key establishment and signatures are vulnerable to Shor's algorithm on a cryptanalytically relevant quantum computer (NIST IR 8547). Certificates still use classical algorithms (Cloudflare). | high |
| c3 | No quantum computer has factored RSA-2048. The ONCD/NSA/CISA statement says recent advances "do not present an immediate and widespread threat". | high |
| c4 | Qubit estimates for RSA-2048 fell: 20M (Gidney & Ekera 2019), under 1M (Gidney 2025), under 100k (Webster et al., Pinnacle, 2026). Each assumes that paper's hardware. | high |
| c5 | Harvest now, decrypt later (NIST). | high |
| c6 | Post-quantum cryptography is new maths that runs on classical computers. It is not quantum key distribution (NIST). | high |
| c7 | ML-KEM is FIPS 203 and ML-DSA is FIPS 204. NIST published both on 13 Aug 2024. | high |
| c8 | RFC 10024 (Aug 2026) defines X25519MLKEM768. It is on by default in Chrome 131+, Edge 131+, Firefox 132+ and Safari 26+. | high |
| c9 | 73% of human connections to Cloudflare use post-quantum encryption (3 Dec 2026). About 15% of origins use hybrid ML-KEM (29 Sept 2026). | high |
| c10 | NIST IR 8547: quantum-vulnerable public-key cryptography is deprecated after 2030 and disallowed after 2035. | high |
| c11 | The NSA told national security system owners to "immediately accelerate" the move to PQC (2 Dec 2026). This is confirmed only through The Record, a secondary source. | medium |
| c12 | Joint ONCD/NSA/CISA statement, 2 Dec 2026: "do not present an immediate and widespread threat". | high |
| c13 | The video's own summary, not a reported fact. | high |

## Facts changed during research (all of them)

1. **"traffic" became "connections".** Cloudflare says "73% of human connections", not traffic (c9).
2. **Origins: 18% became about 15% (Sept 2026).** 18% does not appear on any Cloudflare page. The 29 Sept 2026 post says "just about 15% of origins" (c9).
3. **The Cloudflare post is dated 3 Dec 2026, not 1 Dec** (c2, c9).
4. **NSA "immediately accelerate" is confirmed only through a secondary source.** The Record reports it. nsa.gov and the advisory PDF returned HTTP 403, so the claim stays at medium confidence (c11).
5. **"<100k qubits" is now credited to Webster et al.** (Pinnacle, arXiv 2602.11457), not Cain et al. Cain's abstract gives no RSA-2048 count (c4).
6. **Post-quantum certificates line replaced.** No 2026 measurement of post-quantum certificates was found. The script uses Cloudflare's "still use classical certificates" line instead (c2).
7. **The Anthropic lattice README is not used.** It covers ML-KEM/ML-DSA parameters, not RSA.

Source: the "Changes from the brief" section of `sources.md`.
