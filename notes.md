# Day 1 notes

## Project goal
A tool that reads web server logs and flags scraper bots,
so small site owners can review and block them.

## Log line breakdown
Example line:
203.0.113.7 - - [26/Nov/2026:10:15:32 +0500] "GET /login HTTP/1.1" 404 512 "-" "python-requests/2.31"

- 203.0.113.7: the address of the computer that made the request
- [26/Nov/2026:10:15:32 +0500]: date and time of the request
- "GET /login HTTP/1.1": method, page asked for, protocol
- 404: status code, the page was not found
- 512: bytes the server sent back
- "-": referrer, where the visitor came from (none here)
- "python-requests/2.31": user-agent, the software making the request

## Status codes
200 OK, 301 redirect, 403 forbidden, 404 not found, 500 server error

## Why bots look different

A bot sends requests continuously and very fast, and often hits the same
pages again and again. A person browses slowly, clicks a few pages, and
pauses between clicks. Bots also tend to use a script as their user-agent
(like python-requests), have no referrer, and ask for pages that don't exist.
One log line proves nothing. A bot is spotted by its pattern across many lines.

## Problem statement
BotGuard reads web server access logs and flags visitors that behave like
scraper bots, so small site owners can review and block them. It never
blocks automatically and it explains why each visitor was flagged.

## Definitions
- Visitor: all requests from one IP address (and user-agent) in the log.
- Bot (for this project): a visitor that sends many requests very quickly,
  often to many different pages, often with a script user-agent or no referrer.
- Human: a visitor with a normal browser, slower and irregular requests.

## Scope
- In scope: scraper / aggressive crawler detection from access logs.
- Out of scope (future work): login attacks, spam sign-ups, live blocking.

## Labeling plan
Main data: a public labeled dataset (source: TBD).
Extra test data: simulated traffic on a site I own, with known labels.
Labels will come from the dataset or from how I generated the traffic,
not from rules built on the model's own features.

## Observations from the data

- Some user-agents contain bot names such as Googlebot, bingbot and
  AhrefsBot. These are bots that announce themselves, so I can treat
  them as bots.
- Googlebot appears in two forms: a desktop version and a mobile version
  that starts with an Android/Chrome description. A rule must look for
  "bot" in the text, not only for "Chrome" or "Mobile".
- The busiest IPs make thousands of requests, far more than a typical visitor.
- The other top user-agents are ordinary browsers (Chrome, Firefox), which
  look like human visitors.

## Caution about labels

- A bot can lie about its user-agent, so a bot pretending to be Chrome would
  be labelled "human" by this rule. This is a known limitation.
- If I label by user-agent, I must not give the model the user-agent as a
  feature. The model should learn from behaviour only (request count, speed,
  pages visited), otherwise it just relearns my labeling rule.
  Bot keywords used for labeling: bot, spider, crawler, crawl, slurp

## Visitor definition
Visitor = one IP address. Reason: simple, and I can group all requests per IP.
My sample has 6,510 visitors from 200,000 requests.

## Labels
Rule: a visitor is a bot (1) if any of its requests has a user-agent
containing bot, spider, crawler, crawl or slurp. Otherwise person (0).

Result: 6,015 persons, 495 bots (7.6%). 4 visitors had mixed agents.

Baseline: a model that always says "person" is 92.4% accurate, so accuracy
alone is not a good measure here.

Limitation: bots that hide behind a normal browser name are labelled as
persons, so "person" means "not a declared bot".

## Feature ideas (guesses to test later)

Each feature is one number per visitor (one IP). These are my guesses
about how bots differ from people. I will test them in Task 7.

1. request_count: how many requests the visitor made.
   Guess: bots make more requests than people.

2. requests_per_minute: request_count divided by the minutes between the
   visitor's first and last request.
   Guess: bots go faster.

3. unique_pages: how many different pages (path values) the visitor asked for.
   Guess: crawlers visit many different pages, people visit a few.

4. avg_gap_seconds: average time between one request and the next.
   Guess: bots have shorter gaps.

5. gap_std_seconds: how much those gaps vary (standard deviation).
   Guess: bots are regular (small variation), people are uneven.

6. error_share: share of requests with a status of 400 or above.
   Guess: bots hit more missing pages. (Needs checking, because my sample
   may contain few errors.)

7. static_share: share of requests for images, CSS and JavaScript files.
   Guess: browsers load these along with pages, bots often skip them.

8. no_referrer_share: share of requests with a "-" referrer.
   Guess: bots jump straight to pages, people arrive by clicking links.

## Rule
The user-agent is NOT used as a feature, because I built the bot labels
from it. Using it would let the model copy my labeling rule.

## Notes
- Visitors with only one request have no gaps, so features 4 and 5 will
  be empty for them. I will decide how to handle this when I build them.
- Some guesses may be wrong. For example, Googlebot crawls politely and
  slowly, so speed may not separate it well. Testing will show.

  ## Observation: request counts are very uneven
Median visitor makes 3 requests, but the busiest makes 12,332 (mean 30.7).
Over 25% of visitors made only 1 request, so features based on gaps between
requests will be empty for them. I may only model visitors with a minimum
number of requests.

## Feature: error_share
Built as the share of a visitor's requests with status 400-599.
497 of 6,510 visitors (7.6%) have at least one error. Most visitors have 0,
so the feature is sparse. Quick check against labels: (write your result).


## Result: error_share is weak
Average error share: people 2.0%, bots 2.4%. Visitors with any error:
people 7.4%, bots 10.5%. The difference is small, so this feature alone
does not separate bots from people. Decide whether to keep it in Task 7.


## Result: no_referrer_share is strong
Average no-referrer share: people 52%, bots 96%. Bots almost never send a
referrer, because they fetch pages directly. Many people also have none,
so it cannot decide alone. Values are mostly 0 or 1 because many visitors
have only 1-2 requests.

## Result: static_share is moderate
Average static share: people 10.6%, bots 2.6%. Direction matches my guess
(bots skip images and scripts), but values are low overall (median 0),
probably because this site serves few static files through this server.

## Fix: static_share rule
First version (extensions only) missed folder-based static files such as
/image/ and /static/ and fonts like .woff2. Updated rule counts a request as
static if the path starts with /image/, /static/ or /settings/logo, or
contains a static file extension. New result: (add your numbers).

## Result: static_share is strong (after fixing the rule)
Rule: a request is static if the path starts with /image/, /static/ or
/settings/logo, or contains a static file extension.
Average static share: people 86%, bots 6%. Browsers load page assets
automatically, crawlers usually do not.
Limitation: the folder names are specific to this site, so the rule needs
changing for other sites. A bot that loads assets would hide from it.

## Result: requests_per_minute (opposite of my guess)
Median: people 2.0, bots 0.04. I guessed bots would be faster, but the
declared bots (Googlebot, bingbot, AhrefsBot) crawl slowly and spread out
over a long time, while people make short bursts. Span is clipped to at
least 1 minute (option B). Limitation: aggressive bots that hide behind a
browser name are labelled as people, which affects this result.


## Result: gap features separate strongly
Median average gap: people 6.6 s, bots 1,775 s. Declared bots crawl slowly,
so they have large gaps. An aggressive bot hiding behind a browser name
would look like a person here, which is a limitation.

## Decision: train only on visitors with 3+ requests (option A)
Visitors with fewer than 3 requests show no rhythm (no gap standard deviation),
so I exclude them. 3,309 of 6,510 visitors remain: 2,875 people and 434 bots
(13.1% bots). 88% of bots are kept. New lazy baseline: 86.9% accuracy.
Limitation: the model will not judge visitors with only 1-2 requests.


## Feature comparison (provisional, to confirm on filtered table)
Best: static_share, avg_gap_seconds, no_referrer_share
(gap_std_seconds and requests_per_minute also strong).
Weakest: error_share (2.0% vs 2.4%).
Overlap: gap and speed features describe the same idea (timing);
request_count and unique_pages both describe volume.


## Models (80/20 stratified split, random_state=42, 662 test visitors, 87 bots)

| Model | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Lazy (always person) | 0.869 | 0 | 0 | 0 |
| Simple rule | 0.979 | 0.951 | 0.885 | 0.917 |
| Logistic regression | 0.989 | 0.944 | 0.977 | 0.960 |
| Decision tree | 0.967 | 0.822 | 0.954 | 0.883 |
| Random forest | 0.988 | 0.976 | 0.931 | 0.953 |

- A simple two-condition rule already reaches 97.9%, so ML adds about one
  point here. Polite crawlers are easy to spot by behaviour.
- Logistic regression missed the fewest bots (2). Random forest raised the
  fewest false alarms (2). The decision tree was worst (18 false alarms).
- The test set has only 87 bots, so differences of a few visitors between
  models are not conclusive. I confirm with 5-fold cross-validation.
- The rule's features were chosen after comparing group averages that
  included test visitors, so the rule has a mild advantage.
- Threshold experiment (random forest, exploratory only): 0.3 gave 3 FP and
  3 FN, 0.5 gave 2 FP and 6 FN, 0.7 gave 2 FP and 10 FN. I did not tune the
  threshold on the test set.
- A false alarm costs the owner a review (or a lost customer if blocked
  blindly). A missed bot keeps crawling. BotGuard only flags, so ___.

  ## Error analysis (random forest, test split)
- 2 false alarms. One is a Firefox 17 agent (a 2012 browser in a 2019 log)
  with no images and no referrer: probably a hidden bot my label missed.
  The other may be Google rendering traffic. To verify with hostnames.
- 6 missed bots, including the busiest crawler (12,332 requests). It is the
  only fast bot (40 requests/minute); the model learned that bots are slow.
  Several others load images like a browser (static share 0.6-0.7).
- The model has learned "slow, no images, no referrer means bot". It is
  weakest on fast bots, which are the kind an owner most wants to catch.

## Cross-validation (5-fold)
Logistic regression F1 0.934, decision tree 0.920, random forest 0.944,
spread 0.02-0.03. The models are tied within noise. I choose the random
forest as default for its higher precision (0.965), because a false alarm
costs a review or a lost customer.

## Error analysis (user-agents checked)
- False alarms: one is Google-AMPHTML (an automated Google fetcher whose name
  has no "bot", so my label rule missed it). The other is an old Firefox 17
  agent with no images or referrer and 7-minute gaps, possibly a hidden bot
  (unverified). So precision is likely understated: some "false alarms" are
  label errors, not model errors.
- Missed bots: all six are declared crawlers (Googlebot x2, AhrefsBot x3,
  YandexBot). The busiest Googlebot is the only fast bot (40 requests/min);
  the model learned that bots are slow. Several others load static files.
- The model learned "slow, no images, no referrer = bot", not "bot" itself.
  It is weakest on fast bots and on bots that fetch assets.

## Hostname check (client_hostname.csv)
Only 2.3% of 258,445 lookups resolved; most are home ISPs, so failure to
resolve proves nothing. Of 21 Googlebot-agent visitors, 5 resolved and all 5
went to googlebot.com (genuine). The other 16 are unverified, not fake.
Neither false alarm has a hostname, so they stay unverified. I use the file
only as partial confirmation, not to create labels.

## Feature importance (random forest)
static_share 0.307, requests_per_minute 0.220, gap_std_seconds 0.199,
avg_gap_seconds 0.106, no_referrer_share 0.065, unique_pages 0.052,
request_count 0.043, error_share 0.008.
- The three timing features hold 0.525 together, so timing matters most as
  a group; they overlap and share the credit.
- no_referrer_share is strong alone but adds little beyond static_share.
- error_share is almost unused, which matches my early finding.
- Importance shows what the model uses, not what makes a visitor a bot.

## Feature importance: two measures disagree
Built-in importance: static_share 0.307, requests_per_minute 0.220,
gap_std_seconds 0.199, avg_gap_seconds 0.106, no_referrer_share 0.065.
Permutation importance (F1 drop on test set): static_share 0.688,
no_referrer_share 0.306, all others <= 0.015.
- The timing features are correlated, so shuffling one is compensated by
  the others; permutation importance understates them.
- Predictions depend mainly on static_share and no_referrer_share, which
  matches my two-condition rule (97.9% vs forest 98.8%).
- Limitation: a bot that loads images and sends a referrer would look like
  a person. (Ablation result: ___)
- Importance shows what the model uses, not what causes bot behaviour.

## Ablation (random forest, 5-fold CV)
| Features | Precision | Recall | F1 |
|---|---|---|---|
| All 8 | 0.965 | 0.924 | 0.944 |
| Static + referrer only | 0.894 | 0.970 | 0.930 |
| Timing only | 0.915 | 0.852 | 0.881 |
| All except static + referrer | 0.927 | 0.852 | 0.888 |

- Two features come within noise of all eight (F1 0.930 vs 0.944), but with
  more false alarms.
- Timing alone and the six non-static/referrer features each reach about
  0.88, so the signal is redundant across feature groups.
- Permutation importance overstated static_share and no_referrer_share,
  because correlated timing features compensate when one is shuffled.
- All of this measures separation of declared, slow crawlers from people. It
  does not show robustness to a fast bot or one that loads images and sends
  referrers. I keep all 8 features for the best precision.

## Generalisation test (later slice of the same log)
A slice of 200,000 lines from a later period (2h of one day), excluding
visitors seen in training: 2,856 visitors, 56 bots (2.0%).

| | Test split | Later slice |
|---|---|---|
| Precision | 0.976 | 0.750 |
| Recall | 0.931 | 0.536 |
| F1 | 0.953 | 0.625 |

- The model missed 26 of 56 bots and raised 10 false alarms. Accuracy of
  98.7% is misleading because only 2% of visitors are bots.
- 56 bots is a small sample, so these numbers are uncertain by several
  points, but the drop is large.
- Likely causes (not tested): a different mix of bots, bots that load images
  or send referrers, and label noise from user-agent-only labels.
- Same site, same log file: this tests drift over time, not a different
  website. A different site would probably score lower.
- I report this as is and did not tune the model on this slice.


2. **It generalises worse over time.** Training covers about 5 hours of early
   morning traffic (13% bots among visitors with 3+ requests); the later test
   slice covers 1h20m of afternoon traffic (2% bots). Recall fell from 0.93
   to 0.54 and precision from 0.98 to 0.75. Three things changed together:
   (a) the shorter window, which caps measured gaps (cutting training data
   to 80 minutes roughly halved bot gaps, 1,783 s to 850 s); (b) time of day,
   since later bots are still faster than morning bots even at the same
   window length (125 s vs 850 s); and (c) the bot share, which lowers
   precision because false alarms weigh more when bots are rare. I could not
   separate the causes. Use logs of similar length and traffic mix to the
   training data.


## Window-length check
Training window: 00:26 to 05:33 UTC (5h07m). Cut to the first 80 minutes:
428 visitors, 186 bots (43%); bot median gap 850 s (full sample 1,783 s,
later slice 125 s). Window length explains part of the drift, not all of it.
Bot share also differs: 13% in training, 43% in the early window, 2% in the
later slice, which lowers precision on bot-poor traffic.