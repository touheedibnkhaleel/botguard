# BotGuard

BotGuard reads a web server access log and flags visitors that behave like
bots, so small site owners can review them. It never blocks anything
automatically, it can replace IP addresses with random IDs, and it says why
each visitor was flagged.

> Status: v0.1.0, a student project. Read "Limitations" before relying on it.

## How it works
1. Parse an nginx/Apache combined-format log.
2. Group requests by IP (one IP = one visitor).
3. Build 8 behaviour features per visitor (no user-agent is used):
   request count, unique pages, error share, no-referrer share,
   static-file share, requests per minute, average gap, gap variation.
4. A random forest gives each visitor a bot probability.
5. The top reasons are the features where the visitor is closer to the
   typical bot than the typical person.

Visitors with fewer than 3 requests are not judged.

## Install
```
git clone https://github.com/touheedibnkhaleel/botguard.git
cd botguard
pip install -r requirements.txt
pip install -e .
```

## Train and run
The model file is not in the repo. Train it on your own copy of the data:
```
python -m botguard.train data/access.log
python -m botguard.cli analyze data/access.log --max-lines 200000 --hash-ips --top 15
```
Options: `--threshold 0.5`, `--out results.csv`, `--hash-ips`.

Example output (IPs hashed):
```
430 of 3309 visitors flagged (threshold 0.5). Review before blocking anything.

visitor        bot_probability  flagged  reasons
91e1c236b536   1.0              True     static_share=0.00 (bot 0.00, person 0.95); ...
```
This example ran on the training sample, so it shows the tool working, not
its accuracy.

## Data
Training data: Kaggle "Web Server Access Logs" by eliasdabbas
(https://www.kaggle.com/datasets/eliasdabbas/web-server-access-logs), a log
from one e-commerce site. Check the dataset's licence before reuse. I used the
first 200,000 lines (22 January 2019, 00:26 to 05:33 UTC, about 5 hours). Raw
logs contain real IP addresses and are not included in this repo.

## Results (80/20 split, 662 test visitors, 87 bots)
| Model | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Lazy (always person) | 0.869 | 0 | 0 | 0 |
| Simple rule | 0.979 | 0.951 | 0.885 | 0.917 |
| Logistic regression | 0.989 | 0.944 | 0.977 | 0.960 |
| Decision tree | 0.967 | 0.822 | 0.954 | 0.883 |
| Random forest | 0.988 | 0.976 | 0.931 | 0.953 |

5-fold cross-validation F1: logistic regression 0.934, decision tree 0.920,
random forest 0.944. The models are tied within noise, and a two-condition rule is close behind (accuracy 0.979 vs 0.988, F1 0.917 vs 0.953). I use the random forest by default
because it raises the fewest false alarms.

Later time slice (2,856 new visitors, 56 bots): precision 0.75, recall 0.54,
F1 0.63. Performance drops noticeably over time.

## Limitations
2. **It generalises worse over time.** Training covers about 5 hours of early
   morning traffic (13% bots among visitors with 3+ requests); the later test
   slice covers 1h20m of afternoon traffic (2% bots). Recall fell from 0.93
   to 0.54 and precision from 0.98 to 0.75. Three things changed together: the
   shorter window, which caps measured gaps (cutting training data to 80
   minutes roughly halved bot gaps, 1,783 s to 850 s); the time of day (later
   bots are still faster than morning bots, 125 s vs 850 s); and the bot
   share, which lowers precision because false alarms weigh more when bots
   are rare. I could not separate the causes. Use logs of similar length and
   traffic mix to the training data.

## Responsible use
Use it only on logs you own or have permission to analyse. Treat flags as
suggestions for review, not a reason to block. IPs are personal data, so
use `--hash-ips` when sharing output.
Only load model files you trained yourself: they are Python pickle files and
can run code when loaded.

## Tests
```
python -m pytest -q
```

## Roadmap
Dashboard, live log tailing, per-site retraining, configurable static-file
rules, Fail2ban export.

## License
MIT