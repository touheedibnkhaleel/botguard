# BotGuard: project notes

## Project goal
BotGuard reads web server access logs and flags visitors that behave like
bots, so small site owners can review them. It never blocks anything
automatically and it explains why each visitor was flagged.

## Data
- Source: Kaggle "Web Server Access Logs" (eliasdabbas), one e-commerce site.
- Working sample: the first 200,000 lines, 22 January 2019, 00:26 to 05:33
  UTC (about 5 hours).
- Raw logs and the hostname CSV contain real IPs, so they stay in `data/`
  and are ignored by Git.

## Reading the log
- One line = one request: IP, time, method, page, status, bytes, referrer,
  user-agent. Parsed with a regular expression for the combined log format.
- Match rate: 199,998 of 200,000 lines. The 2 failures were junk non-web
  requests (a BitTorrent handshake and a TLS handshake sent to a web port,
  both status 400). Excluded.
- 497 visitors had at least one 4xx/5xx error.
- Status codes: 200 OK, 301 redirect, 403 forbidden, 404 not found,
  500 server error. Referrer "-" means none.
- One log line proves nothing. A bot shows up as a pattern across many lines.

## Definitions
- Visitor: all requests from one IP address. Limitation: one IP can be many
  people (offices, universities).
- Bot (label 1): a visitor whose user-agent contains bot, spider, crawler,
  crawl or slurp in any request (a "declared bot"). Otherwise person (0).
  The model learns from behaviour, not from the label rule.
- The user-agent is NOT a model feature, because the labels come from it.
- 4 visitors had mixed agents and count as bots.

## Labels
- All visitors: 6,510 = 6,015 people + 495 bots (7.6%).
- Lazy baseline (always "person"): 92.4% accurate, so accuracy alone misleads.
- Limitation: a bot hiding behind a normal browser name is labelled "person",
  so "person" means "not a declared bot". Some automated agents without
  "bot" in the name (Google-AMPHTML) are also mislabelled.
- No simulated-traffic test was run. It is future work.

## Observations
- Requests per visitor are very uneven: median 3, mean 30.7, max 12,332;
  over 25% of visitors made one request.
- Googlebot (desktop and mobile), bingbot and AhrefsBot are among the
  busiest visitors. The mobile Googlebot agent starts with an Android/Chrome
  description, so the label rule must look for "bot" in the text.
- The site serves images from /image/ and static files from /static/, and
  its pages make background calls such as /site/ping.

## Features (one number per visitor): guess vs result
| Feature | My guess | Result |
|---|---|---|
| request_count | bots make more | opposite: training medians person 17, bot 8 |
| unique_pages | bots visit more pages | opposite: person 15, bot 8 |
| error_share | bots hit more errors | weak: mean 2.0% vs 2.4% |
| no_referrer_share | bots arrive directly | strong: mean 0.52 vs 0.96 |
| static_share | bots skip assets | strong: mean 0.86 vs 0.06 |
| requests_per_minute | bots are faster | opposite: median 2.0 vs 0.04 |
| avg_gap_seconds | bots have shorter gaps | opposite: median 6.6 s vs 1,775 s |
| gap_std_seconds | bots are more regular | opposite: median 11.9 vs 1,460 |

- static_share: a first rule (file extensions only) gave people 0.11, bots
  0.03. Counting paths that start with /image/, /static/ or /settings/logo
  fixed it (0.86 vs 0.06). These folder names are specific to this site.
- Speed and gaps were the opposite of my guess: declared bots (Googlebot,
  bingbot, AhrefsBot) crawl slowly over hours, while people make short bursts
  (a page plus its images within seconds).
- requests_per_minute uses a span of at least 1 minute so a single-request
  visitor never divides by zero.
- Timing features overlap (speed and gaps), and so do request_count and
  unique_pages.

## Decision: only visitors with 3+ requests
Visitors with 1 or 2 requests show no rhythm (no gap standard deviation).
- 3,309 of 6,510 visitors remain: 2,875 people and 434 bots (13.1%).
- 88% of bots are kept, but only 48% of people.
- New lazy baseline: 86.9% accuracy.
- Limitation: BotGuard gives no verdict on visitors with fewer than 3 requests.

## Code
- `botguard/` package: parser, labels, features, model, train, cli.
- Packaged code reproduces my notebook exactly: feature table (3309, 8),
  2,875 / 434 labels. pytest and GitHub Actions pass.

## Models (80/20 stratified split, random_state=42; 662 test visitors, 87 bots)
| Model | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Lazy (always person) | 0.869 | 0 | 0 | 0 |
| Simple rule | 0.979 | 0.951 | 0.885 | 0.917 |
| Logistic regression | 0.989 | 0.944 | 0.977 | 0.960 |
| Decision tree | 0.967 | 0.822 | 0.954 | 0.883 |
| Random forest | 0.988 | 0.976 | 0.931 | 0.953 |

- The forest is about one point ahead of the simple rule in accuracy (0.988
  vs 0.979) and about four in F1 (0.953 vs 0.917).
- Logistic regression missed the fewest bots (2). The forest raised the fewest
  false alarms (2). The tree was worst (18 false alarms).
- The rule's features were picked after comparing group averages that
  included test visitors, so it has a mild advantage.
- Only 87 test bots, so a few visitors of difference are not conclusive.
- Threshold experiment (forest, exploratory, not tuned on test): 0.3 gave 3 FP
  and 3 FN, 0.5 gave 2 FP and 6 FN, 0.7 gave 2 FP and 10 FN.
- BotGuard only flags. A false alarm costs a review or a lost customer, so
  false alarms are the costlier mistake and I default to the random forest.

## Cross-validation (5-fold, F1)
Logistic regression 0.934, decision tree 0.920, random forest 0.944, spread
0.02-0.03. The models are tied within noise.

## Error analysis (random forest, user-agents checked)
- 2 false alarms: one is Google-AMPHTML, an automated Google fetcher whose
  name has no "bot" (a label error, not a model error). The other is an old
  Firefox 17 agent with no images or referrer and 7-minute gaps, possibly a
  hidden bot (unverified). So precision is probably understated.
- 6 missed bots, all declared crawlers (Googlebot x2, AhrefsBot x3,
  YandexBot). The busiest Googlebot (12,332 requests) is the only fast bot
  (40 requests/min). Several others load static files.
- The model learned "slow, no images, no referrer = bot", not "bot" itself.
  It is weakest on fast bots and on bots that fetch assets.

## Hostname check (client_hostname.csv)
Only 2.3% of 258,445 lookups resolved (mostly home ISPs), so failure to
resolve proves nothing. Of 21 Googlebot-agent visitors, 5 resolved and all 5
went to googlebot.com. The other 16 are unverified, not fake. Neither false
alarm has a hostname. The file is used only as partial confirmation.

## Feature importance
Built-in importance (forest): static_share 0.307, requests_per_minute 0.220,
gap_std_seconds 0.199, avg_gap_seconds 0.106, no_referrer_share 0.065,
unique_pages 0.052, request_count 0.043, error_share 0.008.
Permutation importance (F1 drop): static_share 0.688, no_referrer_share
0.306, everything else <= 0.015.
- The timing features are correlated, so shuffling one is compensated by the
  others, and permutation importance understates them.
- Importance shows what the model uses, not what makes a visitor a bot.

## Ablation (random forest, 5-fold CV)
| Features | Precision | Recall | F1 |
|---|---|---|---|
| All 8 | 0.965 | 0.924 | 0.944 |
| Static + referrer only | 0.894 | 0.970 | 0.930 |
| Timing only | 0.915 | 0.852 | 0.881 |
| All except static + referrer | 0.927 | 0.852 | 0.888 |

- Two features come within noise of all eight, but with more false alarms.
- Timing alone, and the six other features, each reach about 0.88: the
  signal is redundant across feature groups.
- This measures separation of declared, slow crawlers from people. It does not
  show robustness to a fast bot or one that loads images and sends referrers.
  I keep all 8 features for the best precision.

## Generalisation test (later slice of the same log)
1h20m of afternoon traffic, visitors seen in training excluded: 2,856
visitors, 56 bots (2.0%).

| | Test split | Later slice |
|---|---|---|
| Precision | 0.976 | 0.750 |
| Recall | 0.931 | 0.536 |
| F1 | 0.953 | 0.625 |

- 26 of 56 bots missed, 10 false alarms. Accuracy (98.7%) misleads because
  only 2% of visitors are bots. With 56 bots the numbers are uncertain by
  several points, but the drop is large.
- Same site, same file: this tests drift over time, not another website.
- Reported as is. I did not tune the model on this slice.

## Why the later slice scored lower (window-length check)
Training window 00:26 to 05:33 UTC (5h07m). Cut to its first 80 minutes: 428
visitors, 186 bots (43%), bot median gap 850 s (full sample 1,783 s, later
slice 125 s). Bot share was 13% in training, 43% in the early window and 2%
in the later slice, which lowers precision on bot-poor traffic.
- Window length explains part of the drift, not all: bots are still faster in
  the later slice than in the matched morning window.
- Three changes happened together (window length, time of day, bot share), so
  I could not separate the causes.
- Use BotGuard on logs of similar length and traffic mix to the training data.

## Limitations
1. Labels come from user-agents: only declared bots are labelled bots.
2. Weaker over time (see above).
3. Weak against fast bots and bots that load images or send referrers.
4. One site, one period; the static-file rule uses this site's folder names.
5. No verdict for visitors with fewer than 3 requests.
6. One IP can be many people.
7. Small test sets (87 and 56 bots).
8. The dashboard is untested; the IP pseudonymisation uses a random per-run
   salt.

## Still to do
Report, final check of README and model card, release v0.1.0.