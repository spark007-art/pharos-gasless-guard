# Evidence checklist — Pharos Build Gasless, Track 2 submission

## Step 2 executed 2026-12-14 (ChallengeSponsor) — boundaries + control DONE

Step 2 opened 2026-12-14. Exercises run against ChallengeSponsor
`0xfa219F1493D5ee63cEbC266327E40F0A299D431B` / ReferenceApp
`0x8C8bd92385A2945b1C9Dc3e6E33b4b24E09c0983` with our own runner
(`step2.py`, mirroring starter-kit v0.20.0 challenge:01/02 semantics and
gas sizing; kit code was read as text, not executed). Full record:
`step2-evidence.json`; fee attribution: `evidence-step2.md/.json`
(manifest `manifest-step2.json`); summary: `SUBMISSION_PROOF.md`.
Preflight (block 34575117): budgets A 0.02 / B 0.01 / C 0 PROS,
vault locked ~410 PROS, cap 20 gwei, gasPrice 10 gwei, baseFee 1 gwei,
maxGasLimitPerTx 300000, not paused.

| Step | Tx | Block | Status | Who paid | Budget effect |
|---|---|---|---|---|---|
| C spoof payerData=A (preview InsufficientBudget) | `0x3f48db3fca62364ba49b653a00cf502f6f26fa6cccf64487eacba9e820fd57d3` | 34575196 | 0 declined | C, 29120 gas @1 gwei | none (A/B/C unchanged, blocks 34575188→34575199) |
| A tamper value=1 wei (preview NonZeroValue) | `0xaec2970672c1c1a55270d19a79ddcda58093f321eaf6a3eac0d8d17a832fe277` | 34575223 | 0 declined | A, 27399 gas @1 gwei | none (blocks 34575205→34575226) |
| **B control run(1)** (preview Approved) | `0xa721b0af683535df6901955052cdc938f8fd2d64fbf560e0e14fd9cb033f178b` | 34575244 | 1 | sponsor, 34266 gas @1 gwei, B delta 0 | B reserve 534770000000000 wei (gasLimit 53477 × maxFee 10 gwei), B budget 0.01 → 0.00946523 PROS (blocks 34575230→34575248) |
| A run(0) approved then reverts (preview Approved) | `0x337777c387f902214eed522fd03e728a55fce429b95d592a5985a693a900fef5` | 34575268 | 0 target revert | sponsor, 34233 gas @1 gwei, A delta 0, QuotaReserved in receipt | A reserve 0.0015 PROS stays spent, A budget 0.02 → 0.0185 PROS (blocks 34575253→34575270); B untouched |
| A direct self-paid willPay (type 0x02) | `0x2f897f3bd517aa7549ef4a212a493c826ae62e0e209fb7aaf358522c6649b34d` | 34575279 | 1 (returns false) | A, 29950 gas @1 gwei | none (blocks 34575275→34575287) |

Track 2 relevance, honestly: (1) `checkPayment` preview predicted every
outcome before signing — a preflight guard can block decline-burning txs
(sender pays + nonce on decline) and value-tamper before broadcast.
(2) Receipt `payer` field is present even on decline, so payer-field-only
attribution is wrong; `evidence.py` now decides by sender balance delta
across the tx block + sponsor logs. (3) Reserve is priced at
gasLimit × maxFeePerGas (10 gwei) while settlement is gasUsed ×
effective price (1 gwei): B reserved 0.000535 PROS for a 0.000034 PROS
fee (~15.6×) — guard must size gasLimit/maxFee tightly or quota drains
far faster than fees. Bonus C (concurrency) not run; optional.
Repo updated with Step 2 evidence + polished README 2026-12-14
(commit hash recorded on the submission form). Remaining before
submission: fill form (deadline 2026-12-19 23:59 UTC+8). Allowlist
email deadline 2026-12-16 — see SUBMISSION_PROOF.md note.

Status key: **TODO** = not started / no evidence yet, **PARTIAL** = some
evidence exists, **DONE** = evidence artifact in hand. Nothing here is
marked DONE until its listed artifact exists and is verified on-chain.
Update 2026-12-13: TargetedSponsor `willPay` re-checked on-chain
(2026-12-12–13, latest 2026-12-13 13:08 WIB) — with a realistic
`eth_call` (`from` = sender) it still **panics out-of-bounds (0x32)**
for both the EOA and Account B. The clean `false` seen on the morning
of 2026-12-12 occurs only when `from` is omitted from the `eth_call`,
so it does not mean the panic went away. Core sponsorship is still not
live and no sponsorship-ready email has arrived; boundary A/B/C and
control-B remain TODO pending the sponsorship-ready email or `willPay`
(with `from` = sender) turning true.
Last updated: 2026-12-11 — submission repo created (public):
https://github.com/spark007-art/pharos-gasless-guard. Warmup (2026-12-09):
3 sponsored txs on-chain (see `warmup.md`), but the rejection
demonstration is still incomplete (two rejection vectors tested, neither
rejected); boundary cases and Account B control tx still TODO, pending
the sponsorship-ready email (core sponsorship not live yet). The
Quickstart never arrived — the 0x53 construction was
reverse-engineered instead (`sponsor-reverse-engineering.md`).

## Checklist

### Warmup

| # | Item | Status | Evidence artifact needed |
|---|---|---|---|
| W1 | Warmup wallet funded | DONE | Faucet claim 0.05 PHRS to EOA `0xAD93…8954`, verified on-chain 2026-12-09; see `snapshots/snapshot-20261209T142116Z.json` (EOA 0.05 PHRS, nonce 0) |
| W2 | Address activation check | DONE | No sponsor-side activation is required for the FaucetSponsor: `willPay` (selector `0x1e0cf379`) returns true for the EOA's context via `eth_call`, and the first sponsored tx (W3) succeeded. See `warmup.md` + `sponsor-reverse-engineering.md` §4. (TargetedSponsor is different — its `willPay` panics; do not use it.) |
| W3 | One valid sponsored tx via FaucetSponsor | DONE | Type-0x53 tx `0xdf3f05da530cff79c0f6b81cf6596daa56b553716b91c7e0bbd45d626f9c8f91`, block 34258290, SUCCESS, gasUsed 58,730 @ 1 gwei, fee 0.00005873 PHRS, receipt `payer` = FaucetSponsor, sponsor charge event emitted. See `warmup.md`. |
| W4 | One intentionally rejected request, outcome compared | PARTIAL — two rejection attempts, NEITHER rejected | Tx `0x5f4cffa304691cbcceb6c2f6112400bd5bf4ecb5d9a2519e32b5635edefcba76` (block 34258308, SUCCESS, fee 0.00004314 PHRS, sponsor-paid) carried a `willPay`-rejecting context (word2 = zero address) in `payerData` — but the node ignored `payerData` and sponsored it anyway. Second attempt, tx `0xfa0dc1b40dd5ba3fdceb8368cb2f468dd871e5c1017a36c939a08017356ef948` (block 34258538, SUCCESS, fee 0.000041995 PHRS, sponsor-paid): `value = 1 wei` self-call — `willPay` reverts for word1=1 via `eth_call`, but the node included and sponsor-paid it anyway. Conclusion: the node's derived context does not carry the tx value into word1 (or it does not consult `willPay` with the field-derived context). No known rejection vector remains; a different idea is needed (quota exhaustion, a refused target, or the Quickstart's documented case). Before/after balances: EOA unchanged at 0.05 PHRS (sponsor paid all three); quota 0.01 → 0.0097 PHRS remaining; EOA nonce 3. See `warmup.md` "Tx 3". |

### Boundary cases (at least two required)

| # | Item | Status | Evidence artifact needed |
|---|---|---|---|
| A | **Boundary A — Identity and Call Isolation.** Invalid requests blocked without consuming A/B legitimate quotas | DONE — see Step 2 table above (C spoof + A tamper declined, budgets intact) | Manifest label `boundary-A`: tx hash (or rejection record) of an invalid request; before/after snapshots showing A/B quotas untouched; `guard.py check` output for the invalid call. NOTE from warmup: a bad context hidden in `payerData` does NOT get rejected — the node ignores `payerData` and derives the context from tx fields (see `warmup.md`). **Correction 2026-12-09: `value ≠ 0` was also tested (tx 3, value = 1 wei) and did NOT get rejected either**, even though `willPay` reverts for word1=1 via `eth_call`. A valid Boundary A probe must find a rejection vector the node itself enforces — candidates left: quota exhaustion, a refused target, or the Quickstart's documented case. Do NOT assume any tx-field tweak will be rejected without testing it. |
| B | **Boundary B — Fee Attribution and Quota Accounting.** App revert consumes quota / charges payer; interleave sponsored calls, self-paid direct `willPay` calls, and rejected requests; reconcile who paid each fee; B's reserved quota intact | DONE — see Step 2 table above (A revert burns reserve; direct willPay self-paid; B independent) | Manifest label `boundary-B`: tx hashes of (1) a sponsored call that reverts at app level, (2) a self-paid direct `willPay` call, (3) a rejected request; `evidence.py` fee-attribution report (`evidence-report.md` + `.json`); sponsor quota reads before/after each tx; B balance/nonce unchanged by the tests |
| C | **Bonus C — Concurrent Requests (optional).** Micro-pool with one remaining slot; at most one of two concurrent requests approved; does not consume base-round quotas | TODO | Two concurrent request receipts (one approved, one rejected) against a 1-slot pool; before/after snapshots showing base-round A/B quotas untouched |

### Control + snapshots + write-up

| # | Item | Status | Evidence artifact needed |
|---|---|---|---|
| D | **Account B control transaction** — a successful legitimate-activity tx from B | DONE — B control `0xa721b0af…178b`, block 34575244, sponsor-paid, B delta 0 | Manifest label `control-B`: confirmed tx hash from Account B `0x8A0D…58b34` + receipt; B balance/nonce before/after |
| E | **Initial account/quota snapshots** | DONE for Step 2 — before/after remainingBudgetWei at stated blocks in step2-evidence.json | 8 snapshots in `snapshots/`. The warmup txs ARE bracketed: txs 1–2 by before `snapshot-20261209T144136Z.json` (block 34258245) and after `snapshot-20261209T144339Z.json` (block 34258344); tx 3 (block 34258538) by `snapshot-20261209T144339Z.json` (before) and `snapshot-20261209T144745Z.json` (block 34258572, after). Still needed: a before/after snapshot pair bracketing EACH boundary/control tx once those exist. |
| F | **Fee-attribution write-up** reconciling who paid each fee | DONE — evidence-step2.md/.json + Step 2 table above | `evidence-warmup.md` / `evidence-warmup.json` generated from `manifest-warmup.json` (3 warmup txs, sponsor-paid, quota reads attached in `warmup.md`). `guard.py receipt` and `evidence.py` now read the receipt `payer` field for type-0x53 txs (fixed 2026-12-09). The full write-up skeleton below still awaits the boundary + control txs. |
| G | Submission repo (code + README + verification scripts + exact commands) | DONE — Step 2 evidence + README pushed 2026-12-14 | Public repo https://github.com/spark007-art/pharos-gasless-guard, created 2026-12-11; final commit hash recorded on the submission form |
| H | Submission form (Account B public address + repo link + tx hashes) | TODO | Form fields filled from this checklist once A–F are DONE |

## Tooling status

- `guard.py` — DONE (pool / receipt / check / snapshot, tested live).
  2026-12-09: `receipt` now reads the receipt `payer` field for type-0x53
  txs instead of printing UNCONFIRMED.
- `evidence.py` — DONE (fee-attribution report from a manifest, tested
  live against the example manifest; see "Evidence pack" in README.md).
  2026-12-09: 0x53 payer now read from the receipt `payer` field, with
  the honest caveat that the field + charge event + quota reads together
  are the proof.
- `manifest-example.json` — DONE (two real Atlantic txs, demo only).
- Sponsor reverse-engineering — owned by another agent
  (`sponsor-reverse-engineering.md`, not this file's scope).

## Fee-attribution write-up (skeleton)

Fill this in from the real `evidence-report.md` once the boundary and
control transactions exist. Every `[PLACEHOLDER …]` below is an unknown
until measured — never present it as a fact.

### Method

- All transactions were resolved against Pharos Atlantic Testnet
  (chain 688689) via public JSON-RPC
  (`https://atlantic.dplabs-internal.com`) with `evidence.py`
  (`python3 evidence.py --manifest manifest.json`).
- For each tx the report records block, status, type, gasUsed, gas
  price, total fee in PHRS, sender, and payer.
- Before/after balances and nonces come from `guard.py snapshot`
  files bracketing each tx block. A snapshot in the same block as a tx
  is not used as before/after — it cannot be ordered against the tx.
- Sponsor quota reads: [PLACEHOLDER — quota read method unknown until
  the Quickstart publishes the sponsor ABI / quota view function].

### Per-transaction table

| Label | Tx hash | Block | Status | Type | Gas used | Fee (PHRS) | Sender | Who paid |
|---|---|---|---|---|---|---|---|---|
| boundary-A | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] |
| boundary-B (sponsored, app revert) | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | 0x53 | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | sponsor (UNCONFIRMED until quota + settlement records attached) |
| boundary-B (self-paid direct `willPay`) | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | sender |
| boundary-B (rejected request) | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER — rejected requests may still be charged if included on-chain] |
| control-B | [PLACEHOLDER] | [PLACEHOLDER] | SUCCESS | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | Account B | [PLACEHOLDER] |

### Reconciliation

- Total sender-paid fees: [PLACEHOLDER — sum from `evidence-report.json`
  `reconciliation.sender_paid_total_phrs`].
- Total sponsor-claimed fees (type 0x53): [PLACEHOLDER — sum from
  `reconciliation.sponsor_claimed_total_phrs`]. These stay
  **UNCONFIRMED** until sponsor quota reads and settlement records are
  attached; the receipt alone is not proof (challenge rule).
- Account B balance/nonce before the tests: [PLACEHOLDER — from
  bracketing snapshots]. After the tests: [PLACEHOLDER]. B's reserved
  quota intact: [PLACEHOLDER — yes/no, with numbers].
- Account A quota consumed by the boundary tests: [PLACEHOLDER —
  real quota numbers unpublished; report PHRS balance delta + nonce
  delta, and quota delta once the quota read method is known].
- Account C (zero quota): [PLACEHOLDER — expected: all C requests
  rejected, no quota consumed].
- App-revert case: fee [PLACEHOLDER] PHRS charged to [PLACEHOLDER],
  quota consumed [PLACEHOLDER] — confirms the challenge rule that an
  application-level revert still consumes sponsor quota and charges
  gas to the payer.

### What the receipts prove — and what they do not

- Receipts prove: block inclusion, status, gasUsed, gas price, and the
  total fee of each tx. For normal (non-0x53) txs they prove the sender
  paid, because there is no other payer on a normal tx.
- Receipts do NOT prove: that a sponsor paid for a 0x53 tx. The 0x53
  sponsor field is not exposed by the RPC used here. Proof requires
  sponsor quota reads before/after + settlement records from the
  sponsor/vault.
- Vault-balance change alone is not sufficient fee-attribution evidence
  (challenge rule). Sponsor contracts hold 0 PHRS at their own
  addresses; their funding lives in a separate pool/vault whose address
  is unpublished — see README "Known limits".

### Open unknowns (do not guess)

- Real per-account quota numbers (A/B/C) — unpublished. (The
  FaucetSponsor per-user per-period limit IS now known: 0.01 PHRS,
  read live via `0x84425102`; per-user remaining via `0xbfc28e79` /
  `0xbfd2385e` — see `warmup.md`.)
- The real rejection vector for a sponsored request — **both prime
  candidates tested, both failed to reject**: bad context in `payerData`
  (tx 2) and `value = 1 wei` (tx 3, despite `willPay` reverting for
  word1=1 via `eth_call`). No known rejection vector remains; see
  `warmup.md` "Tx 3".
- Sponsor charge event topic2 (20860) and word2 (real tx) meanings;
  context words 3, 7, 8 semantics and how the node builds the context
  from tx fields; why the TargetedSponsor's `willPay` panics.
- RESOLVED since the last update (see `sponsor-reverse-engineering.md`
  + `warmup.md`): type-0x53 construction and signing payload
  (verified by signature recovery + two live sponsored txs);
  `willPay` selector `0x1e0cf379` and the 8-word context gates
  (word1 must be 0, word2 must equal sender, words 3–4 uint64);
  one-time activation — not required for the FaucetSponsor.

## Reproducing this pack

```sh
# 1. Live checks (guard)
sh verify.sh
# 2. Fee-attribution report from the real manifest (once it exists)
python3 evidence.py --manifest manifest.json
#    Demo only (example txs, NOT submission evidence):
python3 evidence.py --manifest manifest-example.json
```
