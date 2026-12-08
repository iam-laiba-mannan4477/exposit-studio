# Sources: Is HTTPS dying? Is RSA dead? (checked 2026-12-06; review fixes 2026-12-08)

Primary sources unless marked secondary. Every claim id matches script.json. c12 was removed on 2026-12-08.

## c1 (high)
HTTPS is not being replaced: the change is to TLS key establishment (and later signatures), moving to post-quantum algorithms such as ML-KEM, deployed in TLS 1.3 as hybrid key agreement.

- [primary] IETF RFC 10024: Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3, Aug 2026 (read 2026-12-06): https://datatracker.ietf.org/doc/rfc10024/
- [primary] NIST IR 8547 (final), Transition to Post-Quantum Cryptography Standards, Oct 2026 (read 2026-12-06): https://csrc.nist.gov/pubs/ir/8547/final

## c2 (high)
NIST IR 8547 (final, Oct 2026), section 2.1.1, PDF p. 10, on ECDSA, RSA and EdDSA: 'These algorithms are vulnerable to Shor's Algorithm on a cryptanalytically relevant quantum computer.' Section 2.1.2, p. 11, on the key-establishment schemes (elliptic-curve DH/MQV and RSA): 'The key-establishment algorithms in both of these Special Publications are vulnerable to Shor's Algorithm on a cryptanalytically relevant quantum computer.' RSA and ECDSA are widely used for certificate signatures.

- [primary] NIST IR 8547 (final), Oct 2026, sections 2.1.1-2.1.2 (PDF pp. 10-11; text extracted 2026-12-08): https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf
- [primary] Cloudflare: 'those connections still use classical certificates', 3 Dec 2026 (read 2026-12-06): https://blog.cloudflare.com/project-quantum-leap/

## c3 (high)
No quantum computer is known to have factored RSA-2048. NIST: 'No one knows how long it will take to build a cryptographically relevant quantum computer' and asks 'If cryptographically relevant quantum computers don't exist yet, why is developing post-quantum encryption algorithms important now?'; Gidney 2025 is a resource estimate for a future machine: 'a 2048 bit RSA integer could be factored in less than a week by a quantum computer with less than a million noisy qubits'.

- [primary] NIST: What Is Post-Quantum Cryptography? (updated 27 Feb 2026, read 2026-12-08): https://www.nist.gov/cybersecurity-and-privacy/what-post-quantum-cryptography
- [primary] Gidney, How to factor 2048 bit RSA integers with less than a million noisy qubits, arXiv:2505.15917 (read 2026-12-08): https://arxiv.org/abs/2505.15917

## c4 (high)
Estimates of physical qubits to factor RSA-2048 fell: 20 million noisy qubits (Gidney & Ekera 2019), less than a million (Gidney 2025), fewer than 100,000 physical qubits (Pinnacle architecture, Webster et al., 2026), each under its paper's hardware assumptions.

- [primary] Gidney & Ekera, How to factor 2048 bit RSA integers in 8 hours using 20 million noisy qubits, arXiv:1905.09749 (read 2026-12-06): https://arxiv.org/abs/1905.09749
- [primary] Gidney, arXiv:2505.15917 (2025) (read 2026-12-06): https://arxiv.org/abs/2505.15917
- [primary] Webster et al., 2026, The Pinnacle Architecture, arXiv:2602.11457 v2 (read 2026-12-06): https://arxiv.org/abs/2602.11457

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
RFC 10024 (Aug 2026, Proposed Standard) defines X25519MLKEM768, combining ML-KEM with an ECDHE exchange; it is on by default in Chrome 131+, Edge 131+, Firefox 132+ and Safari 26+ (Cloudflare's browser list); a hybrid key agreement stays secure as long as either the ML-KEM or the ECDHE component is unbroken (RFC 10024), so 'if either one holds, you're safe'.

- [primary] IETF RFC 10024 (read 2026-12-06): https://datatracker.ietf.org/doc/rfc10024/
- [primary] Cloudflare docs: Post-quantum support in browsers (modified 24 Jun 2026, read 2026-12-06): https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/

## c9 (high)
Cloudflare, 3 Dec 2026: 'Today, 73% of human connections to Cloudflare's network use post-quantum encryption.' (a post-quantum key exchange) Origins: 'just about 15% of origins that Cloudflare connects to use hybrid ML-KEM' (29 Sept 2026).

- [primary] Cloudflare: Cloudflare will be fully post-quantum in 2027, 3 Dec 2026 (read 2026-12-06): https://blog.cloudflare.com/project-quantum-leap/
- [primary] Cloudflare: Is your domain using post-quantum encryption?, 29 Sept 2026 (read 2026-12-06): https://blog.cloudflare.com/post-quantum-visibility/

## c10 (high)
NIST IR 8547 final (Oct 2026), PDF p. 20: 'NIST will deprecate quantum-vulnerable public-key cryptography after 2030 and disallow its use under NIST standards and guidelines after 2035.' Table 2, PDF p. 22, rows as printed: 'ECDSA [FIPS186] ≥ 112 bits of classical security strength Deprecated after 2030 Disallowed after 2035'; 'EdDSA [FIPS186] ≥ 128 bits of classical security strength Deprecated after 2030 Disallowed after 2035'; 'RSA [FIPS186] ≥ 112 bits of classical security strength Deprecated after 2030 Disallowed after 2035'. Table 4 (key establishment), PDF pp. 23-24: 'Finite Field DH and MQV [SP80056A] ≥ 112 bits of classical security strength Deprecated after 2030 Disallowed after 2035'; 'Elliptic Curve DH and MQV [SP80056A] ≥ 112 bits of classical security strength Deprecated after 2030 Disallowed after 2035'.

- [primary] NIST IR 8547 (final) PDF, Oct 2026, section 4.1, Tables 2 and 4 (text extracted with pypdf 2026-12-08): https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf

## c11 (medium)
NSA, 2 Dec 2026: told owners, operators and vendors of national security systems to 'immediately accelerate' the move to post-quantum cryptography, as reported by The Record (the NSA page refused automated access). The video says 'reportedly told national security systems to speed up the switch'.

- [secondary] The Record: Feds: AI firms disclosed 'recent discoveries' on cryptography; NSA wants quicker switch to quantum resistance, 2 Dec 2026 (read 2026-12-06): https://therecord.media/cisa-oncd-nsa-cryptography-warnings-quantum-resistance-guidance
- [primary] NSA press release, 2 Dec 2026 (HTTP 403 to our reader; linked from The Record): https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/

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

## Changes after the independent review tc8f07b5f41 (2026-12-08)

- c12 (joint ONCD/NSA/CISA statement) deleted with its line: that statement concerned AI-driven advances, not quantum computing.
- c3 no longer relies on the joint statement: 'No quantum computer is known to have factored RSA-2048', sourced to NIST's PQC page and Gidney 2025; neither states outright that none has, hence 'known to'.
- c4: 'on paper' (the estimates are hardware-assumption papers); the <100k estimate is credited 'Webster et al., 2026' (no company name).
- c2 and c10 quote NIST IR 8547 exactly (text extracted from the final PDF with pypdf, with page numbers).
- c8: 'If either one holds, you're safe' (hybrid key agreement, RFC 10024) replaces 'You're protected by both'.
- c9: 'now use a post-quantum key exchange' (Cloudflare's 73% is post-quantum key agreement on connections; certificates are still classical).
- c11: 'reportedly told national security systems to speed up the switch'; the takeaway 'HTTPS stays. Its locks are being changed.' is its own scene (s10).
