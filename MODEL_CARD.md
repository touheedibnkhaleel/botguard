# Model card: BotGuard random forest v0.1.0

**Task:** classify a website visitor (one IP) as bot-like or person-like from
behaviour in an access log.
**Model:** random forest, 200 trees, balanced class weights, random_state 42.
**Inputs:** 8 numeric features per visitor (request count, unique pages,
error share, no-referrer share, static share, requests per minute, average
gap, gap standard deviation). User-agent is not an input.
**Output:** bot probability, plus the top 3 reasons.

## Training data
First 200,000 lines of one e-commerce access log (Kaggle, eliasdabbas),
22 January 2019, 00:26 to 05:33 UTC (about 5 hours). 3,309 visitors with 3+ requests: 2,875 labelled person,
434 labelled bot (13.1%). Labels: a visitor is a bot if any user-agent
contains bot, spider, crawler, crawl or slurp.

## Evaluation
| Setting | Precision | Recall | F1 |
|---|---|---|---|
| Held-out split (662 visitors, 87 bots) | 0.976 | 0.931 | 0.953 |
| 5-fold cross-validation | 0.965 | 0.924 | 0.944 |
| Later time slice (2,856 visitors, 56 bots) | 0.750 | 0.536 | 0.625 |

Baselines on the held-out split: lazy model accuracy 0.869 (catches no bots);
simple two-condition rule F1 0.917.

## Known failure modes
- Misses fast crawlers and bots that load images or send referrers.
- Timing features seem to depend on log window length (hypothesis).
- Label noise: user-agent labels miss disguised bots and automated agents
  without "bot" in the name. Reported precision is likely understated.
- Not tested on any other website.

## Intended use
A first-pass triage tool that a site owner reviews. Not for automatic
blocking, not for security decisions, and not for analysing logs you have
no right to use.