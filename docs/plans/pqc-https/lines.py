"""The script as approved by the owner's brief (2026-12-06), with claim ids. Edited only where a fact did not hold."""
LINES_AS_WRITTEN = [
 ("s1", "Hook", [("Everyone says quantum computers are killing HTTPS and RSA.", []), ("Half of that is wrong.", ["c1", "c9"]), ("Here's what's actually changing.", [])]),
 ("s2", "Not going anywhere", [("First, HTTPS isn't going anywhere.", ["c1"]), ("What's changing is how it agrees on a secret key.", ["c1", "c8"])]),
 ("s3", "The threat", [("Today that key exchange uses elliptic-curve maths, and many certificates use RSA.", ["c2"]),
                       ("A big enough quantum computer running Shor's algorithm could break both.", ["c2"])]),
 ("s4", "Not yet", [("That machine doesn't exist.", ["c3"]), ("No quantum computer has factored an RSA-2048 key.", ["c3"]),
                    ("But the estimates keep falling: from twenty million qubits in 2019 to under a hundred thousand in 2026.", ["c4"])]),
 ("s5", "Harvest now", [("And attackers can record encrypted traffic today and decrypt it later.", ["c5"]), ("That's why the fix starts now.", ["c5"])]),
 ("s6", "The fix", [("The fix isn't quantum encryption.", ["c6"]),
                    ("It's post-quantum cryptography: new maths called ML-KEM that runs on normal computers,", ["c6", "c7"]),
                    ("combined with the old key exchange, so you're protected by both.", ["c8"])]),
 ("s7", "Already live", [("It's already live: Cloudflare says seventy-three percent of human connections to its network are post-quantum encrypted.", ["c9"])]),
 ("s8", "Deadlines", [("So is RSA dead?", []), ("Not yet.", ["c10"]), ("NIST deprecates it after 2030 and disallows it after 2035.", ["c10"])]),
 ("s9", "This week", [("And this week, the NSA told its systems to speed up the switch,", ["c11"]),
                      ("while U.S. agencies said there's no immediate, widespread threat.", ["c12"]),
                      ("The takeaway: HTTPS stays.", ["c1"]), ("Its locks are being changed.", ["c13"])]),
 ("s10", "Summary", [("Here's the whole migration on one page.", []), ("Save it.", [])]),
]


# Trimmed 2026-12-06: the text as written measured 86.6 s (target 60-66 s). Same points, same order, fewer words;
# years, agency names and algorithm names that are cut from the voice stay on screen.
# Script fixes 2026-12-07 (owner, before review): hook, "could be", "to its network", NSA "reportedly", joint statement.
# Reviewer fixes 2026-12-08 (tc8f07b5f41): "the key exchange", "known to", "on paper", "If either one holds" (RFC 10024),
# "now use a post-quantum key exchange", the joint-statement line and c12 removed (it was about AI advances), the NSA
# line names national security systems, and the takeaway gets its own beat (scene s10); the summary moves to s11.
# Script-gate fixes 2026-12-08: the hook says "You've heard"; the summary names HTTPS and RSA (echoes the opening) and cites c1.
LINES = [
 ("s1", "Hook", [("You've heard quantum computing is killing HTTPS and RSA.", []), ("Half of that is wrong.", ["c1", "c3"])]),
 ("s2", "Not going anywhere", [("HTTPS isn't going anywhere.", ["c1"]), ("What's changing is how it agrees on a secret key.", ["c1", "c8"])]),
 ("s3", "The threat", [("Today the key exchange uses elliptic curves, and many certificates use RSA.", ["c2"]),
                       ("A big enough quantum computer could break both.", ["c2"])]),
 ("s4", "Not yet", [("No quantum computer is known to have factored RSA-2048.", ["c3"]),
                    ("But on paper, estimates fell from twenty million qubits to under a hundred thousand.", ["c4"])]),
 ("s5", "Harvest now", [("And traffic recorded today could be decrypted later.", ["c5"]), ("That's why the fix starts now.", ["c5"])]),
 ("s6", "The fix", [("The fix isn't quantum encryption.", ["c6"]),
                    ("It's post-quantum maths, ML-KEM, paired with the old key exchange.", ["c6", "c7", "c8"]),
                    ("If either one holds, you're safe.", ["c8"])]),
 ("s7", "Already live", [("It's already live: Cloudflare says seventy-three percent of human connections to its network now use a post-quantum key exchange.", ["c9"])]),
 ("s8", "Deadlines", [("So is RSA dead? Not yet.", ["c10"]), ("NIST deprecates it after 2030, and disallows it after 2035.", ["c10"])]),
 ("s9", "This week", [("In early December, the NSA reportedly told national security systems to speed up the switch.", ["c11"])]),
 ("s10", "Takeaway", [("HTTPS stays. Its locks are being changed.", ["c1", "c13"])]),
 ("s11", "Summary", [("HTTPS and RSA: the whole migration, on one page. Save it.", ["c1"])]),
]
