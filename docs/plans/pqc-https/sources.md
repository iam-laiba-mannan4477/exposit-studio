# Sources: Is HTTPS dying? Is RSA dead? (checked 2026-12-06)

Primary sources unless marked secondary. Every claim id matches script.json.

## c1 (high)
HTTPS is not being replaced: the change is to TLS key establishment (and later signatures), moving to post-quantum algorithms such as ML-KEM, deployed in TLS 1.3 as hybrid key agreement.

- [primary] IETF RFC 10024: Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3, Aug 2026 (read 2026-12-06): https://datatracker.ietf.org/doc/rfc10024/
- [primary] NIST IR 8547 (final), Transition to Post-Quantum Cryptography Standards, Oct 2026 (read 2026-12-06): https://csrc.nist.gov/pubs/ir/8547/final

## c2 (high)
NIST IR 8547: the elliptic-curve and RSA key-establishment and signature algorithms are 'vulnerable to Shor's Algorithm on a cryptanalytically relevant quantum computer'; RSA and ECDSA are widely used for signatures (certificates).

- [primary] NIST IR 8547 (final), Oct 2026, sections 2.1.1-2.1.2 and 3.1 (read 2026-12-06): https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf
- [primary] Cloudflare: 'those connections still use classical certificates', 3 Dec 2026 (read 2026-12-06): https://blog.cloudflare.com/project-quantum-leap/

## c3 (high)
No quantum computer has factored RSA-2048: the resource estimates below are for machines that do not exist (Gidney 2025: 'could be factored ... by a quantum computer with less than a million noisy qubits'). The joint ONCD/NSA/CISA statement says recent advances 'do not present an immediate and widespread threat'.

- [primary] Gidney, How to factor 2048 bit RSA integers with less than a million noisy qubits, arXiv:2505.15917 (read 2026-12-06): https://arxiv.org/abs/2505.15917
- [primary] CISA: Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities, 2 Dec 2026 (read 2026-12-06): https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities

## c4 (high)
Estimates of physical qubits to factor RSA-2048 fell: 20 million noisy qubits (Gidney & Ekera 2019), less than a million (Gidney 2025), fewer than 100,000 physical qubits (Pinnacle architecture, Webster et al., Iceberg Quantum, 2026), each under its paper's hardware assumptions.

- [primary] Gidney & Ekera, How to factor 2048 bit RSA integers in 8 hours using 20 million noisy qubits, arXiv:1905.09749 (read 2026-12-06): https://arxiv.org/abs/1905.09749
- [primary] Gidney, arXiv:2505.15917 (2025) (read 2026-12-06): https://arxiv.org/abs/2505.15917
- [primary] Webster et al. (Iceberg Quantum), The Pinnacle Architecture, arXiv:2602.11457 v2 (read 2026-12-06): https://arxiv.org/abs/2602.11457

## c5 (high)
Harvest now, decrypt later: an adversary can 'capture encrypted data and hold onto it, in the hopes that a quantum computer will break the encryption down the road' (NIST).

- [primary] NIST: What Is Post-Quantum Cryptography? (updated 27 Feb 2026, read 2026-12-06): https://www.nist.gov/cybersecurity-and-privacy/what-post-quantum-cryptography

## c6 (high)
Post-quantum cryptography is new public-key maths that runs on classical computers; it is not quantum key distribution (quantum encryption).

- [primary] NIST: What Is Post-Quantum Cryptography? (read 2026-12-06): https://www.nist.gov/cybersecurity-and-privacy/what-post-quantum-cryptography

## c7 (high)
ML-KEM is FIPS 203 and ML-DSA is FIPS 204, both published by NIST on 13 August 2024.

- [primary] NIST FIPS 203 (read 2026-12-06): https://csrc.nist.gov/pubs/fips/203/final
- [primary] NIST FIPS 204 (read 2026-12-06): https://csrc.nist.gov/pubs/fips/204/final

## c8 (high)
RFC 10024 (Aug 2026, Proposed Standard) defines X25519MLKEM768, combining ML-KEM with an ECDHE exchange; it is on by default in Chrome 131+, Edge 131+, Firefox 132+ and Safari 26+ (Cloudflare's browser list).

- [primary] IETF RFC 10024 (read 2026-12-06): https://datatracker.ietf.org/doc/rfc10024/
- [primary] Cloudflare docs: Post-quantum support in browsers (modified 24 Jun 2026, read 2026-12-06): https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/

## c9 (high)
Cloudflare, 3 Dec 2026: 'Today, 73% of human connections to Cloudflare's network use post-quantum encryption.' Origins: 'just about 15% of origins that Cloudflare connects to use hybrid ML-KEM' (29 Sept 2026).

- [primary] Cloudflare: Cloudflare will be fully post-quantum in 2027, 3 Dec 2026 (read 2026-12-06): https://blog.cloudflare.com/project-quantum-leap/
- [primary] Cloudflare: Is your domain using post-quantum encryption?, 29 Sept 2026 (read 2026-12-06): https://blog.cloudflare.com/post-quantum-visibility/

## c10 (high)
NIST IR 8547 final (27 Oct 2026): 'NIST will deprecate quantum-vulnerable public-key cryptography after 2030 and disallow its use under NIST standards and guidelines after 2035'; its tables list RSA, ECDSA and EdDSA as deprecated after 2030 and disallowed after 2035.

- [primary] NIST IR 8547 (final) PDF, Oct 2026 (read 2026-12-06): https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf

## c11 (medium)
NSA, 2 Dec 2026: told owners, operators and vendors of national security systems to 'immediately accelerate' the move to post-quantum cryptography (as reported by The Record; the NSA page refused automated access).

- [secondary] The Record: Feds: AI firms disclosed 'recent discoveries' on cryptography; NSA wants quicker switch to quantum resistance, 2 Dec 2026 (read 2026-12-06): https://therecord.media/cisa-oncd-nsa-cryptography-warnings-quantum-resistance-guidance
- [primary] NSA press release, 2 Dec 2026 (HTTP 403 to our reader; linked from The Record): https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/

## c12 (high)
Joint ONCD / NSA / CISA statement, 2 Dec 2026: recent advances 'do not present an immediate and widespread threat to that cryptography'.

- [primary] CISA: Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities, 2 Dec 2026 (read 2026-12-06): https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities

## c13 (high)
The video's own summary, not a reported fact: HTTPS stays; its key exchange (and later its certificates) move to post-quantum algorithms.

- [primary] IETF RFC 10024 (read 2026-12-06): https://datatracker.ietf.org/doc/rfc10024/
- [primary] NIST IR 8547 (final) (read 2026-12-06): https://csrc.nist.gov/pubs/ir/8547/final

## Changes from the brief (fewest words)

- 'traffic' -> 'connections': Cloudflare says '73% of human connections', not traffic.
- Origins 18% -> about 15% (Sept 2026): 18% is not on any Cloudflare page; the 29 Sept 2026 post says 'just about 15% of origins'.
- Cloudflare post date 1 Dec -> 3 Dec 2026.
- NSA 'immediately accelerate': only verified via The Record (secondary); nsa.gov and the advisory PDF returned 403.
- '<100k' is credited to Webster et al. (Pinnacle, arXiv 2602.11457), not Cain et al. (Cain's abstract gives no RSA-2048 count).
- No 2026 measurement of post-quantum certificates was found; the script uses Cloudflare's 'still use classical certificates' line instead.
- The Anthropic lattice README is not used: it concerns ML-KEM/ML-DSA parameters, not RSA.
