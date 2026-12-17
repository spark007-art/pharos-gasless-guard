# Pharos Gasless Guard — Track 2 (Preflight Guard / Diagnostics)

**Team: Spark (solo)** · Build Gasless on Pharos · Pharos Atlantic Testnet
(chain ID 688689) · Account B: `0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34`

A preflight guard for native sponsored transactions (type `0x53`) on
Pharos. Before a wallet signs a sponsored call, the guard answers the
questions that actually cost money when answered wrong:

1. **Will the sponsor approve this call — or decline it and burn the
   sender's gas and nonce?** (`checkPayment` preview + `guard.py check`)
2. **Who actually paid for a transaction, and how much quota did it
   consume?** (`guard.py receipt`, `evidence.py`)
3. **Are the sponsor pools, vault, and per-wallet budgets still healthy?**
   (`guard.py pool`, `guard.py snapshot`, `step2.py preflight`)

The core tool (`guard.py`, `evidence.py`) is **read-only by design**:
Python 3 standard library only, no dependencies, no private keys, no
`.env`, nothing to install. `step2.py` is the boundary runner that
produced the on-chain evidence below; it is the only file that signs,
and only when explicitly run with `broadcast`.

## Step 2 results (2026-12-14, ChallengeSponsor)

Boundaries and control executed against ChallengeSponsor
`0xfa219F1493D5ee63cEbC266327E40F0A299D431B` and ReferenceApp
`0x8C8bd92385A2945b1C9Dc3e6E33b4b24E09c0983` (budgets A 0.02 / B 0.01 /
C 0 PROS; preflight at block 34575117: vault locked ~410 PROS, gas-price
cap 20 gwei, not paused). Full record: [`step2-evidence.json`](step2-evidence.json),
fee attribution: [`evidence-step2.md`](evidence-step2.md), summary:
[`SUBMISSION_PROOF.md`](SUBMISSION_PROOF.md), checklist:
[`EVIDENCE.md`](EVIDENCE.md).

### Boundary 1 — identity & call isolation (on-chain)

| Case | Tx | Outcome |
|---|---|---|
| C (zero budget) spoofs A inside `payerData`, `run(1)` | [`0x3f48db3f…fd57d3`](https://atlantic.pharosscan.xyz/tx/0x3f48db3fca62364ba49b653a00cf502f6f26fa6cccf64487eacba9e820fd57d3) | Declined (`InsufficientBudget` preview), status 0, block 34575196. Sender C paid 29,120 gas @ 1 gwei; no `QuotaReserved` log; A/B/C budgets unchanged (blocks 34575188 → 34575199). |
| A tampers `value = 1 wei`, `run(1)` | [`0xaec29706…fe277`](https://atlantic.pharosscan.xyz/tx/0xaec2970672c1c1a55270d19a79ddcda58093f321eaf6a3eac0d8d17a832fe277) | Declined (`NonZeroValue` preview), status 0, block 34575223. Sender A paid 27,399 gas @ 1 gwei; budgets unchanged (34575205 → 34575226). |

### Boundary 2 — revert & ledger forensics (on-chain)

| Case | Tx | Outcome |
|---|---|---|
| A `run(0)` — approved, then target reverts | [`0x337777c3…fef5`](https://atlantic.pharosscan.xyz/tx/0x337777c387f902214eed522fd03e728a55fce429b95d592a5985a693a900fef5) | Status 0 (target revert), block 34575268. Sponsor paid 34,233 gas @ 1 gwei, A balance delta 0, `QuotaReserved` present. A budget 0.02 → 0.0185 PROS — the 0.0015 PROS reserve stays spent (blocks 34575253 → 34575270). B budget untouched by A's activity. |
| A direct self-paid `willPay` call (type `0x02`) | [`0x2f897f3b…9b34d`](https://atlantic.pharosscan.xyz/tx/0x2f897f3bd517aa7549ef4a212a493c826ae62e0e209fb7aaf358522c6649b34d) | Status 1, returns `false`, block 34575279. A paid 29,950 gas @ 1 gwei; budget unchanged (34575275 → 34575287). |

### Control — Account B (not a boundary)

B `run(1)`:
[`0xa721b0af…178b`](https://atlantic.pharosscan.xyz/tx/0xa721b0af683535df6901955052cdc938f8fd2d64fbf560e0e14fd9cb033f178b),
block 34575244, status 1. Sponsor paid 34,266 gas @ 1 gwei, B balance
delta 0. Reserve 534,770,000,000,000 wei (gasLimit 53,477 = estimate
44,564 × 1.2, × maxFee 10 gwei); B budget 0.01 → 0.00946523 PROS
(blocks 34575230 → 34575248).

## Three findings the guard is built on

1. **Declines are predictable before signing — and expensive if you
   don't.** The sponsor's `checkPayment` preview predicted every Step 2
   outcome (`InsufficientBudget`, `NonZeroValue`, `Approved`) before any
   signature. A declined sponsored tx is still included on-chain with
   status 0, and the *sender* pays its gas and burns the nonce. The
   guard's job is to block those calls at preflight, where they cost
   nothing.
2. **The receipt `payer` field lies by omission.** It is present even
   when the sponsor declines, so payer-field-only fee attribution marks
   declined txs as sponsor-paid. `evidence.py` therefore decides who
   paid from the sender's balance delta across the tx block plus the
   sponsor's logs (`QuotaReserved` / charge events) — that is how the
   table above was reconciled, 5/5 txs resolved.
3. **Quota reserve is priced at maxFee, settlement at effective price.**
   Reserve = `gasLimit × maxFeePerGas` (10 gwei in Step 2); the actual
   fee settled at `gasUsed × 1 gwei`. B reserved 0.000535 PROS for a
   0.000034 PROS fee — ~15.6×. Oversized `gasLimit`/`maxFee` drains a
   wallet's budget far faster than real fees do, so the guard sizes both
   tightly (estimate × 1.2, maxFee from live gas price/base fee) and
   warns on worst-case cost before broadcast.

## Fee attribution, in short

For each tx the evidence pack records block, status, type, gasUsed, gas
price, total fee, sender, and payer — where "payer" is established by
(1) sender balance delta across the tx block, (2) sponsor logs in the
receipt, and (3) `remainingBudgetWei` reads at stated block heights
before/after. Receipts alone prove inclusion and fee size; they do not
prove a sponsor paid. Declined txs: sender paid, no budget movement.
Approved-but-reverted tx: sponsor paid, reserve stays spent. Control:
sponsor paid, sender delta exactly 0. Full reconciliation in
[`evidence-step2.md`](evidence-step2.md) and
[`SUBMISSION_PROOF.md`](SUBMISSION_PROOF.md).

## Reproduce

Read-only checks (no keys, stdlib only):

```sh
python3 guard.py pool                 # sponsor / A/B/C balances + tripwires
python3 guard.py receipt 0xa721b0af683535df6901955052cdc938f8fd2d64fbf560e0e14fd9cb033f178b
python3 guard.py check --from 0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34 \
  --to 0x8C8bd92385A2945b1C9Dc3e6E33b4b24E09c0983 --value 0
python3 guard.py snapshot             # timestamped balance/nonce evidence
sh verify.sh                          # pool + snapshot + receipt + check, live
```

Fee-attribution report from the Step 2 manifest:

```sh
python3 evidence.py --manifest manifest-step2.json \
  --out-md evidence-step2.md --out-json evidence-step2.json
```

Boundary runner (needs `pycryptodome` + `coincurve`; previews are
read-only, `broadcast` spends real budget — A/B/C keys via
`$PHAROS_KEYS_FILE`, an env file with `PRIVATE_KEY_A/_B/_C` lines that
is never committed):

```sh
python3 step2.py preflight   # budgets, vault, cap, warnings
python3 step2.py dry         # checkPayment previews only, nothing sent
PHAROS_KEYS_FILE=/path/to/keys.env python3 step2.py broadcast
```

Optional: set `PHAROS_RPC` (or pass `--rpc <url>` to `guard.py`) for a
different Atlantic endpoint. Default: `https://atlantic.dplabs-internal.com`.

## How this was built (honest notes)

- The Step 2 exercises are an **independent implementation** of the
  starter-kit v0.20.0 `challenge:01`/`challenge:02` semantics and gas
  sizing, written from the Step 2 guide with the kit source read as
  reference. Type-`0x53` construction/signing and the `willPay`
  `PaymentContext` were reverse-engineered earlier from bytecode and
  verified live during warmup — see
  [`sponsor-reverse-engineering.md`](sponsor-reverse-engineering.md) and
  [`warmup.md`](warmup.md) (first sponsored tx
  [`0xdf3f05da…f9c8f91`](https://atlantic.pharosscan.xyz/tx/0xdf3f05da530cff79c0f6b81cf6596daa56b553716b91c7e0bbd45d626f9c8f91),
  sponsor-paid, sender delta 0).
- Sponsor contracts hold 0 PROS at their own addresses; funding lives in
  the SponsorRegistry vault (~410 PROS locked at Step 2 preflight).
  Monitoring sponsor-address balance alone always reads zero — the pool
  monitor says so instead of guessing.
- Bonus concurrency boundary was not run (optional; small added value
  against quota risk). Boundaries are proven against ChallengeSponsor.
  Update 2026-12-16 (after the 2026-12-14 form submission against
  commit `f2d43caa`): a minimal rate-limited demo app,
  `SparkGaslessDemo` at
  `0x2E56BA79679f7876822BB93c0CDD46dE83bbb23A`, was deployed for the
  TargetedSponsor allowlist request — see [`demo/`](demo/README.md).
  Allowlist went live 2026-12-17 (final batch #5) and a gasless
  type-`0x53` `checkIn()` from zero-budget Account C landed with
  sender balance delta 0 wei (tx
  `0x7b5e1589e3e89572357be175c76fdefb427e90aa113f0544b554134e092c1ce2`).
  It does not change the submitted Track 2 deliverable or evidence.
- No private keys in this repo. Secret scan 2026-12-14 clean; only
  env-var names are referenced in `step2.py`. `.env`/`*.env` are
  gitignored.

## Files

| File | What it is |
|---|---|
| `guard.py` | Preflight/diagnostics CLI: `pool` / `receipt` / `check` / `snapshot` (stdlib only) |
| `evidence.py` | Fee-attribution report from a tx manifest (stdlib only) |
| `step2.py` | Step 2 boundary runner: `preflight` / `dry` / `broadcast` |
| `SUBMISSION_PROOF.md` | Submission summary: boundaries, control, reproduce commands |
| `step2-evidence.json` | Preflight, previews, receipts, budget snapshots at stated blocks |
| `evidence-step2.md` / `.json` | Generated fee-attribution report for Step 2 |
| `manifest-step2.json` | Labeled Step 2 tx hashes for `evidence.py` |
| `EVIDENCE.md` | Full checklist (warmup, boundaries, control, repo, form) |
| `warmup.md`, `sponsor-reverse-engineering.md` | Warmup record + `0x53`/`willPay` reverse engineering |
| `evidence-warmup.md` / `.json`, `manifest-warmup.json` | Warmup fee-attribution pack |
| `manifest-example.json`, `evidence-report.*` | Demo manifest + report (not submission evidence) |
| `verify.sh` | Reproducible live check of the read-only tool |
| `demo/` | `SparkGaslessDemo` allowlist demo app: source, deployment, check-in + gasless proof, artifact (added 2026-12-16, allowlist live 2026-12-17) |
| `snapshots/` | Timestamped JSON balance/nonce snapshots |
| `re/` | Reverse-engineering working files (disassembly, probes) |
