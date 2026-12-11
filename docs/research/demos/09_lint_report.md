# Demo 9: script lint

### Before (first-draft opening)

## Script lint: FAIL

92 lines, 1295 words, ~525.4 s; mean grade 4.7; 'you' in 38% of lines.

**Errors**

| Rule | Line | t (s) | Issue |
|---|---|---|---|
| hook | 4 | 16.7 | no question or promise in the first 5 s (first at 16.7 s) |
| promise | 63 | 351.7 | no payoff promise in the first 30 s |
| cta | 2 | 7.2 | call to action at 7.2 s, before the first payoff (30.0 s) |

**Warnings**

| Rule | Line | t (s) | Issue |
|---|---|---|---|
| open_loop | 71 | 399.5 | chapter ch5 ends without pointing forward |
| open_loop | 82 | 463.9 | chapter ch6 ends without pointing forward |
| open_loop | 88 | 497.3 | chapter recap ends without pointing forward |
| passive | 3 | 12.5 | passive voice: 'is shared' |
| grade | 17 | 85.6 | grade 12.3 (target 7-9) |
| passive | 29 | 155.3 | passive voice: 'gets paged' |
| grade | 46 | 252.3 | grade 10.2 (target 7-9) |

### After (the G1 long-form script)

## Script lint: FAIL

95 lines, 1316 words, ~534.4 s; mean grade 4.7; 'you' in 38% of lines.

**Errors**

| Rule | Line | t (s) | Issue |
|---|---|---|---|
| hook | 3 | 10.2 | no question or promise in the first 5 s (first at 10.2 s) |
| jargon | 9 | 34.3 | 'kernel' is used before it is defined |
| jargon | 5 | 16.6 | 'latency' is used before it is defined |
| jargon | 5 | 16.6 | 'throughput' is used before it is defined |

**Warnings**

| Rule | Line | t (s) | Issue |
|---|---|---|---|
| open_loop | 6 | 21.1 | chapter cold ends without pointing forward |
| open_loop | 74 | 408.4 | chapter ch5 ends without pointing forward |
| open_loop | 85 | 472.9 | chapter ch6 ends without pointing forward |
| open_loop | 91 | 506.2 | chapter recap ends without pointing forward |
| grade | 5 | 16.6 | grade 11.6 (target 7-9) |
| grade | 20 | 94.5 | grade 12.3 (target 7-9) |
| passive | 32 | 164.3 | passive voice: 'gets paged' |
| grade | 49 | 261.3 | grade 10.2 (target 7-9) |
