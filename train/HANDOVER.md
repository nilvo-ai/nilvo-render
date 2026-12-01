# Nilvo Training Handover

Last updated: 2026-12-01 (Cairo). Read this before touching anything.

## What this is

Nilvo is an Egyptian-Arabic personal assistant. The work here trains its own small
model: a LoRA adapter on top of a pre-quantized open base model (see `BASE` in
`train/train.py`). The target behavior: replies in Egyptian colloquial, in Nilvo's
style, naming its creator correctly and never naming the underlying model it runs on.

## Pipeline (four phases + what is left)

1. **Data collection (running).** The bot's Cloudflare Worker (not in this repo)
   generates Egyptian-Arabic seed Q&A rows in the background using free LLM APIs,
   respecting their rate limits. It pauses for live user chat and caps itself per day.
   Rows accumulate in worker storage. Filtered pairs from the owner's real chats are
   merged in separately, with anything private or identity-confusing removed.
2. **Dataset build (nightly, 00:30 UTC).** The worker merges seed rows + filtered
   pairs + real chat rows into one untagged dataset and serves it on a
   token-protected endpoint.
3. **Nightly training (00:40 UTC).** `.github/workflows/train.yml` fetches the
   dataset, and when it has at least `min_rows` rows, runs `train/run_train.sh`,
   which pushes a **private** Kaggle dataset and starts the **private** GPU kernel
   `nilvo-train-run`. `train/train.py` trains the LoRA adapter and saves it to the
   kernel output directory.
4. **Quality probe (automatic).** After saving, the kernel answers a fixed set of
   Egyptian test prompts and prints them to the kernel log as `PROBE_Q:` /
   `PROBE_A:` lines, ending with `PROBE_DONE`. The probe checks: Egyptian Arabic
   quality, correct creator name, and refusal to name an underlying model.

Still missing: a held-out evaluation set, a serving plan for the adapter, and any
deployment of the adapter to the live bot. **The adapter is not served anywhere yet.**

## Current status (2026-12-01)

- Merged dataset: ~1,590 rows (about 1,214 generated seed rows, 377 filtered real
  pairs, 3 real chat rows). Target: 2,500 rows before calling the data phase done.
- Pipeline proven end to end on a tiny 56-row smoke dataset: training completed,
  loss fell from ~1.9 to ~1.4 over 2 epochs, adapter saved. That adapter is a
  pipeline test only, not usable quality.
- First full-data run is scheduled for the next nightly window.

## To pick this up

You need three things that are intentionally NOT in this repo:

1. The worker's dataset endpoint URL and its access token (GitHub secret `TRAIN_KEY`).
2. A Kaggle account and API token (GitHub secret `KAGGLE_API_TOKEN`).
3. Access to the worker itself if you change data collection.

Then:

- **Manual training run:** GitHub Actions > `train` > Run workflow. Optional
  `min_rows` input (default 50).
- **Watch a run:** open the `nilvo-train-run` kernel log on Kaggle. Look for
  `rows`, the per-step `loss` lines, `saved adapter`, then the `PROBE_` answers.
- **Adapter output:** the kernel's output directory (`adapter/`), downloadable
  from the kernel page.

## Operating limits learned the hard way

- Cloudflare KV free tier allows 1,000 list and 1,000 write operations per day.
  The worker's cron sweeps stored jobs/reminders every 10 minutes (not every
  minute) because of this. Do not add per-minute KV listing back.
- Background data generation is capped at 240 provider calls/day and pauses for
  5 minutes after any live user message. Live chat always has priority.
- Free LLM providers rate-limit hard; the worker rotates across several and
  treats 429s as normal. Do not work around their limits.
- The names of the providers serving the live bot are deliberately absent from
  this repo. Keep it that way: the bot must never reveal what it runs on.
- This repo is **public**. No keys, tokens, account IDs, personal data, or
  private dataset content in code, docs, commit messages, or workflow logs.

## Next steps

1. Let data collection reach 2,500 rows.
2. Review the next nightly kernel log: `rows`, loss trend, and the probe answers.
3. If probe quality is acceptable, add a small held-out eval, then decide how to
   serve the adapter (merge + host) and how the live bot will fall back to it.
