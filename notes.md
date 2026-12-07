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