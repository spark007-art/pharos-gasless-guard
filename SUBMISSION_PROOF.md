# SUBMISSION_PROOF — Pharos Build Gasless, Track 2 (preflight guard)

Team: Spark (solo). Account B: `0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34`.
Network: Pharos Atlantic Testnet, chain 688689. Step 2 executed 2026-12-14 WIB.
Sponsor: ChallengeSponsor `0xfa219F1493D5ee63cEbC266327E40F0A299D431B`.
Target: ReferenceApp `0x8C8bd92385A2945b1C9Dc3e6E33b4b24E09c0983`.
Explorer: https://atlantic.pharosscan.xyz

Deliverable: `guard.py` (preflight/diagnostics CLI) + `evidence.py`
(fee-attribution report) + `step2.py` (boundary runner). Evidence:
`step2-evidence.json` (preflight, previews, receipts, budget snapshots at
stated blocks), `evidence-step2.md/.json`, `manifest-step2.json`,
`EVIDENCE.md`, `warmup.md`, `sponsor-reverse-engineering.md`.

## Preflight (block 34575117)

Budgets on ChallengeSponsor: A 0.02, B 0.01, C 0 PROS. Vault locked
409.99 PROS, gas-price cap 20 gwei, no pending exit, sponsor not paused,
allowedTarget = ReferenceApp, maxGasLimitPerTx 300000. Network gasPrice
10 gwei, baseFee 1 gwei. A/B/C balances 0.019979 PROS, nonce 1 each.

## Boundary 1 — identity & call isolation (on-chain)

- C (zero budget) spoofs A inside `payerData`, `run(1)`:
  tx `0x3f48db3fca62364ba49b653a00cf502f6f26fa6cccf64487eacba9e820fd57d3`,
  block 34575196, status 0 (declined). Preview `checkPayment` =
  InsufficientBudget. Sender C paid 29,120 gas @ 1 gwei; no QuotaReserved
  log; budgets A/B/C unchanged (blocks 34575188 → 34575199).
- A tampers `value = 1 wei`, `run(1)`:
  tx `0xaec2970672c1c1a55270d19a79ddcda58093f321eaf6a3eac0d8d17a832fe277`,
  block 34575223, status 0 (declined). Preview = NonZeroValue. Sender A
  paid 27,399 gas @ 1 gwei; budgets unchanged (34575205 → 34575226).

Guard relevance: both declines were predictable pre-signing via
`checkPayment`; a decline still burns sender gas + nonce, so the guard
blocks these before broadcast.

## Boundary 2 — revert & ledger forensics (on-chain)

- A `run(0)`, approved then target reverts:
  tx `0x337777c387f902214eed522fd03e728a55fce429b95d592a5985a693a900fef5`,
  block 34575268, status 0. Sponsor paid 34,233 gas @ 1 gwei, A balance
  delta 0, `QuotaReserved` log present. A budget 0.02 → 0.0185 PROS
  (reserve 0.0015 = gasLimit 150000 × maxFee 10 gwei stays spent;
  blocks 34575253 → 34575270). B budget untouched by A's activity.
- A direct self-paid `willPay` call (type 0x02):
  tx `0x2f897f3bd517aa7549ef4a212a493c826ae62e0e209fb7aaf358522c6649b34d`,
  block 34575279, status 1, returns false. A paid 29,950 gas @ 1 gwei;
  budget unchanged (34575275 → 34575287).

Guard relevance: (1) receipt `payer` field exists even on decline —
attribution must use sender balance delta + sponsor logs, which
`evidence.py` now does; (2) quota reserve is priced at maxFee (10 gwei)
while settlement is effective price (1 gwei), so oversized
gasLimit/maxFee drains quota ~15× faster than actual fees — the guard
sizes both tightly.

## Control — Account B (not a boundary)

B `run(1)`: tx `0xa721b0af683535df6901955052cdc938f8fd2d64fbf560e0e14fd9cb033f178b`,
block 34575244, status 1. Sponsor paid 34,266 gas @ 1 gwei, B balance
delta 0. Reserve 534,770,000,000,000 wei (gasLimit 53,477 = estimate
44,564 × 1.2, × maxFee 10 gwei); B budget 0.01 → 0.00946523 PROS
(blocks 34575230 → 34575248).

## Reproduce

```sh
python3 guard.py pool            # sponsor/vault diagnostics
python3 evidence.py --manifest manifest-step2.json \
  --out-md evidence-step2.md --out-json evidence-step2.json
# boundary runner (needs A/B/C keys in env file, never committed):
.venv-step2/bin/python step2.py dry        # previews only
.venv-step2/bin/python step2.py broadcast  # re-runs exercises, spends budget
```

No private keys in this repo: secret scan 2026-12-14 clean (only env-var
names referenced in `step2.py`).

## Note on allowlist email (deadline 2026-12-16 23:59 UTC+8)

TargetedSponsor allowlisting is for sponsoring our own deployed app
contract (Tracks 2/3). Our deliverable is a preflight tool, not an app
contract; deploying a dummy app just to get allowlisted adds review
surface without strengthening the Track 2 story, and boundaries are
already proven against ChallengeSponsor. Recommendation: skip the
allowlist email unless we decide to add a live gasless demo contract.
