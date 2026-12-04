# NOCTIX Engine

[![ci](https://github.com/Lutreras333/noctix-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/Lutreras333/noctix-engine/actions/workflows/ci.yml)

A read-only reconciliation engine in Python 3.13. Its first slice is a
three-way trust-account reconciliation for law firms: bank statement, firm
trust journal and client ledgers, ingested from CSV and PDF and matched to
the cent. NOCTIX is my pre-launch studio: nothing here has run for a client,
and every fixture is fictional.

Nothing in this engine can move money. There is no disbursement code, no
signatory capability, and no write path to any ledger. `act/` is an empty
package today. When it is written, rule 8 will require an idempotency key
committed to the run record before any external write.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/first-slice-dark.svg">
  <img alt="Diagram of the First Slice. Two inputs on the left: a bank statement, CSV or PDF and exactly one, with its period, opening and closing balance and every line; and the firm's trust books, an interchange CSV with the journal balance and per-client ledgers. Both enter run_first_slice, one read-only call with four stages in order. Ingest: parse_bank_csv or parse_bank_pdf, and parse_trust_books. Verify: reconcile, which checks that the three balances agree to the cent or produces findings, and find_stale_client_funds. Act, drawn dashed because it is not built: act/ is an empty package, and the run records intent none and takes no external action. Report: render_three_way_report writes Markdown a client can read, and the record keeps its SHA-256 digest, not the text. Every stage appends to the run record on the right: SQLite, append-only, each event hash-chained to the one before it, halts recorded too, reopened cold after a completed run and the chain re-verified. The report leaves the last stage: balanced, or every finding with its evidence, plus the stale-funds review. Below: a stage that cannot proceed halts the run with a client-readable reason written to the record, and the caller gets SliceError with the same words. A discrepancy still completes the run." src="docs/img/first-slice-light.svg" width="880">
</picture>

## Run it

    uv sync
    uv run pytest                              # 209 tests, 2 golden reports
    uv run ruff check . && uv run ruff format --check .
    uv run python tools/check_money_paths.py   # the float ban, enforced by AST
    uv run pyright                             # strict, zero errors
    uv run python docs/img/figures.py --check  # the README figure matches its generator

Python 3.13. Every dependency is pinned in `uv.lock` and justified in
`DEPENDENCIES.md`. The fixtures under `tests/fixtures` are fictional bank
statements and trust books, labeled as such inside the files.

## What it prints

The balanced case from the fictional fixtures; the discrepancy case prints
every finding with its evidence.

```
# Three-way trust reconciliation: IOLTA ****1234

As of 2026-07-31.

## Documents read

- Bank statement, IOLTA ****1234, period 2026-07-01 to 2026-07-31: 4 transactions, opening balance $80,000.00, closing balance $87,421.50.
- Firm trust books as of 2026-07-31: journal balance $87,421.50; 3 client ledgers, 6 entries.

## The three balances

| Balance | Amount |
| --- | ---: |
| Bank closing balance | $87,421.50 |
| Firm trust journal | $87,421.50 |
| Sum of client ledgers | $87,421.50 |

**BALANCED.** All three balances agree to the cent as of 2026-07-31.

## Leakage review

The stale-funds review ran and flagged no client balances.
```

## Status

The First Slice is complete: a read-only three-way trust-account
reconciliation for law firms (bank statement, firm trust journal, sum of
client ledgers, to the cent, as Florida Rule 5-1.2 requires), with
hostile-document ingest for CSV and PDF statements, stale-funds leakage
review, a hash-chained run record, and a client-readable report. `act/`
is empty. The production billing system I built and operate for an air-cargo company
lives in a separate, private repository (case study:
[wwcargo-billing-platform](https://github.com/Lutreras333/wwcargo-billing-platform));
NOCTIX is pre-launch, and
this engine is the reusable core its first client systems will be built on.

## Design rules

1. Write for the client's next engineer; the interpreter is the second reader.
2. Simple means unentangled, not short: a money path reads top-to-bottom in
   one place, and no function asks a reader to hold more than about four
   live facts.
3. Modules are deep, with interfaces far smaller than implementations, and
   the engine is judged by how thin each client's overlay stays.
4. Money is a Decimal inside a frozen type, born only at a parsing boundary;
   float never touches a ledger path.
5. Parse, don't validate: after ingest, illegal data is unrepresentable.
6. In ambiguity, halt loudly with a client-readable reason: never guess,
   never let an error pass silently, never auto-resolve past the
   verification gate.
7. Assert the positive and the negative space of every invariant; a firing
   assertion is the product working, not the product failing.
8. Every external write carries an idempotency key committed to the run
   record before the call.
9. The append-only run record is the proof: every report claim resolves to a
   timestamped record a stranger, or an auditor, can reperform.
10. Tests are the executable spec: golden documents per client, Hypothesis
    properties on the money math, a regression test for every incident,
    zero tolerated flakes.
11. Duplication is cheaper than the wrong abstraction: the engine absorbs a
    pattern only after it repeats verbatim across clients.
12. Full-word names from one committed glossary; comments carry the why and
    the contract, updated in the same diff or deleted, and no cleverness
    anywhere money moves.

## Layout

    src/noctix_engine/
      money.py     the Money type, the only currency representation
      domain.py    frozen value types shared across stages
      ingest/      boundary parsers: hostile documents in, proven values out
      verify/      reconciliation and leakage analysis over proven values
      act/         empty today; typed intents will live here
      record/      the append-only, hash-chained run record
      report/      client-readable artifacts from the record
    tools/         build gates, including the float ban
    docs/img/      the README figure, both themes written by figures.py
    tests/         the executable spec

## Gates

The gates, in order: `ruff check` and `ruff format --check`,
`python tools/check_money_paths.py`, `pyright` (strict, zero errors),
`pytest`. CI runs them on every push. Red means stop and look, never rerun
to green. Two early public runs were red: one pinned an action tag that did
not resolve, one shifted a fixture line under a pinned assertion. Each was
fixed in the commit that followed.

The review rule is mine: I read every change to `money.py`, `verify/` and
`act/` before it lands. This repository has no pull requests, so that review
leaves no trace here.

## How this was built

Built in August 2026 with Claude Code, and the commit messages say so. The
rules and the gates came out of a research pass I ran and adopted, and
agents wrote the five modules to them. A review pass by further agents
raised findings, each was challenged by a second agent, and commit 08235c6
fixes the nine that survived. I decide what ships and I answer for it. I
read every change to money.py, verify/ and act/ and can walk through them,
including the Money type and the record's hash chain.

## License

Source-available for reading and evaluation. All rights reserved; see
`LICENSE`.
