# Warmup record — Pharos Build Gasless, Track 2

Date: 2026-12-09 (~21:36–21:44 WIB). Network: Pharos Atlantic Testnet,
chain 688689. RPC: https://atlantic.dplabs-internal.com.
Warmup wallet (user EOA): `0xAD93B068D752C69e93ECCFCa292e1d761bcF8954`.
Sponsor: FaucetSponsor `0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356`
(TargetedSponsor was NOT used — its `willPay` panics for every context;
see `sponsor-reverse-engineering.md` §3).

Method: type-0x53 transactions built and signed with the EOA key, using
the signing payload verified by the reverse-engineering work
(`keccak256(0x53 || rlp([chainId, nonce, maxPriorityFeePerGas,
maxFeePerGas, gasLimit, to, value, data, accessList, payer, payerData]))`,
v = y-parity). Both txs: maxFeePerGas 2 gwei, maxPriorityFeePerGas 0,
gasLimit 100000, value 0, data `0x`, accessList `[]`, payer =
FaucetSponsor, to = EOA itself (self-call). 2 broadcasts total (no
fallback needed — the valid tx succeeded first try).

## Before / after

| | Before (snapshot `snapshot-20261209T144136Z.json`, block 34258245) | After (snapshot `snapshot-20261209T144339Z.json`, block 34258344) |
|---|---|---|
| EOA balance | 0.050000 PHRS | 0.050000 PHRS (unchanged — the sponsor paid both fees) |
| EOA nonce | 0 | 2 |
| A / B / C balance+nonce | 0.019979 PHRS, nonce 1 each | unchanged |
| FaucetSponsor / TargetedSponsor balance | 0 PHRS | 0 PHRS (funding lives in the vault, not at the sponsor address) |

FaucetSponsor quota usage for the EOA (`0xbfc28e79`, best-guess name
`getUsage(address)` → `(period, remaining)`):

| | Before | After |
|---|---|---|
| `0xbfc28e79(EOA)` | (0, 0) | (20796, 9800000000000000) = (current period, **9.8e15 wei = 0.0098 PHRS remaining**) |
| `0xbfd2385e(EOA)` (best-guess quota view → `(remaining, period)`) | not read before | (9800000000000000, 20796) — agrees with the usage view |
| Per-user per-period limit (`0x84425102`) | 10^16 wei = 0.01 PHRS | 10^16 wei = 0.01 PHRS |
| `currentPeriod()` (`0x06040618`) | not read before | 20796 |
| Pool remaining (`0x7b80889b`) | 999.987730301 PHRS (RE report, ~21:20 WIB) | 999.986576469 PHRS |

Remaining-quota arithmetic (verified): limit 10^16 wei minus 10^14 wei
per sponsored tx = 9.9e15 after tx 1, 9.8e15 after tx 2. The 10^14 wei
per-tx reservation equals `gasLimit (100000) × effective gas price
(1 gwei)` — i.e. the worst-case fee, reserved from quota at charge time
whether or not that much gas was actually used. Actual gas used was
lower (58,730 and 43,140), but the quota deduction was the full
reservation both times.

## Tx 1 — valid sponsored tx (warmup step 2) ✅

- Hash: `0xdf3f05da530cff79c0f6b81cf6596daa56b553716b91c7e0bbd45d626f9c8f91`
- Block 34258290, status SUCCESS (1), type 0x53, nonce 0
- gasUsed 58,730 @ effective gas price 1 gwei → fee 58,730,000,000,000
  wei = **0.00005873 PHRS**
- Receipt field `payer`: `0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356`
  (FaucetSponsor). EOA balance unchanged → **the sponsor paid**.
- Sponsor charge event in the receipt (1 log, FaucetSponsor, topic0
  `0x7aeb3a6fc5527c1e9210b99d13a68b8456610b8d2d24aa64cf8ae060a911f372`,
  topic1 = EOA, topic2 = 20860 — see "Corrections" below):
  data words = `[0, 100000000000000, 9900000000000000]`
  = `[nonce, gasLimit × 1 gwei reservation, remaining quota after tx]`.
- `willPay` pre-check via `eth_call` with the exact context
  (word1=0, word2=EOA, word3=0, word4=100000, word5=2 gwei, word6=0,
  word7=0, word8=0) returned **true** before sending.

## Tx 2 — "intentionally rejected" request (warmup step 3) ⚠️ NOT REJECTED

- Hash: `0x5f4cffa304691cbcceb6c2f6112400bd5bf4ecb5d9a2519e32b5635edefcba76`
- Block 34258308, status SUCCESS (1), type 0x53, nonce 1
- gasUsed 43,140 @ 1 gwei → fee 43,140,000,000,000 wei =
  **0.00004314 PHRS**
- Receipt field `payer`: FaucetSponsor. EOA balance unchanged →
  **the sponsor paid this tx too**.
- Sponsor charge event: data words = `[1, 100000000000000,
  9800000000000000]` = `[nonce, reservation, remaining quota]`.
- Construction: identical to tx 1 except `payerData` carried a
  PaymentContext `willPay` rejects (word2 = zero address instead of
  the sender). `willPay` was verified via `eth_call` to return **false**
  for that exact context before broadcasting.
- **Outcome: the node did NOT reject it.** It was included, succeeded,
  and sponsor-paid exactly like the valid tx. Conclusion: `payerData`
  is NOT the channel the node uses to build the PaymentContext — the
  context is derived from the tx fields (sender, value, gas, fees),
  which were identical to tx 1, so the derived context was valid and
  the sponsor approved it. The bad context in `payerData` was ignored.

### Comparison (what warmup step 3 asked for)

| | Valid tx (tx 1) | "Rejected" tx (tx 2) |
|---|---|---|
| Included? | yes, block 34258290 | yes, block 34258308 |
| Status | SUCCESS | SUCCESS |
| Who paid | FaucetSponsor | FaucetSponsor |
| Fee | 0.00005873 PHRS | 0.00004314 PHRS |
| EOA charged? | no (balance unchanged) | no (balance unchanged) |
| Quota consumed | 10^14 wei reservation | 10^14 wei reservation |
| Difference | — | gasUsed lower (43,140 vs 58,730); otherwise identical in kind |

Step 3 as specified ("send one intentionally rejected request") did not
produce a rejection: the rejection vector chosen (bad context in
`payerData`) is not a rejection vector on this node. **Warmup step 3 is
therefore NOT complete as a rejection demonstration.** The most likely
real rejection vector is a tx whose *derived* context fails `willPay`
— e.g. `value = 1 wei` (word1 must be 0; `willPay` reverts on any
nonzero word1). That probe was NOT attempted (broadcast budget and the
stop-on-unexpected-result rule); it is the recommended next step, one
broadcast, same caps (gas ≤ 100000, maxFee 2 gwei, max exposure
0.0002 PHRS if the EOA is charged).

## Tx 3 — true-rejection probe, `value = 1 wei` (~21:47–21:50 WIB) ⚠️ ALSO NOT REJECTED

- Hash: `0xfa0dc1b40dd5ba3fdceb8368cb2f468dd871e5c1017a36c939a08017356ef948`
- Block 34258538, status SUCCESS (1), type 0x53, nonce 2
- Self-call, gasLimit 100000, maxFeePerGas 2 gwei, maxPriorityFeePerGas 0,
  payer FaucetSponsor, payerData `0x` — identical to tx 1 except
  **value = 1 wei** (and nonce 2). One broadcast only.
- gasUsed 41,995 @ 1 gwei → fee 41,995,000,000,000 wei =
  **0.000041995 PHRS**
- Receipt field `payer`: FaucetSponsor. EOA balance unchanged at
  0.05 PHRS → **the sponsor paid this tx too**.
- Sponsor charge event: data words = `[2, 100000000000000,
  9700000000000000]` = `[nonce, reservation, remaining quota]`.
  Quota views after: `0xbfc28e79(EOA)` = (20796, 9.7e15),
  `0xbfd2385e(EOA)` = (9.7e15, 20796) — remaining quota fell from
  9.8e15 to **9.7e15**, i.e. a third 10^14 wei reservation was taken.
  EOA nonce is now 3.
- Pre-broadcast `willPay` check: `eth_call` with the corresponding
  context (word1=1, word2=EOA, word3=0, word4=100000, word5=2 gwei,
  word6=0, word7=0, word8=0) **reverted** (`execution reverted: `, code 3),
  exactly as the RE report predicts for any nonzero word1.
- **Outcome: the node did NOT reject it either.** It was included,
  succeeded, and sponsor-paid exactly like txs 1–2. The signing payload
  was verified by sender recovery before broadcast (recovered EOA).
- **Conclusion: the node's derived context does NOT carry the tx value
  into word1** (or the node does not consult `willPay` with the
  field-derived context at all). Both candidate rejection vectors have
  now failed: bad context in `payerData` (tx 2) and `value ≠ 0` (tx 3).
  No known tx-field-derived rejection vector exists. The node appears to
  approve any well-formed 0x53 tx from the EOA via the FaucetSponsor
  within quota. **Warmup step 3 remains incomplete** — a rejection
  demonstration needs a different idea (e.g. exceeding the per-user
  quota, a target the sponsor refuses, or the Quickstart's documented
  rejection case), and no further probe broadcasts were attempted
  (one-broadcast budget; stop-on-unexpected-result rule).
- Pool remaining after tx 3: 999.985747146 PHRS (was 999.986576469 after
  tx 2 — down 0.000829323 PHRS, again more than our 0.0001 reservation;
  same unexplained pattern as before, not attributable to our txs).

### Warmup totals (3 txs)

| | tx 1 (valid) | tx 2 ("rejected") | tx 3 (value=1 probe) |
|---|---|---|---|
| Included? | yes, block 34258290 | yes, block 34258308 | yes, block 34258538 |
| Status | SUCCESS | SUCCESS | SUCCESS |
| Who paid | FaucetSponsor | FaucetSponsor | FaucetSponsor |
| Fee | 0.00005873 PHRS | 0.00004314 PHRS | 0.000041995 PHRS |
| EOA charged? | no | no | no |
| Quota reserved | 10^14 wei | 10^14 wei | 10^14 wei |
| Quota remaining after | 9.9e15 wei | 9.8e15 wei | 9.7e15 wei |

## Corrections to the reverse-engineering report (from these two txs)

- **Event topic2 is NOT `currentPeriod()`.** Both receipts' sponsor
  events carry topic2 = 20860, but `currentPeriod()` reads 20796 now.
  Topic2's meaning is UNKNOWN (it is constant across the old real tx
  and both warmup txs).
- **Event data word3 is the REMAINING quota, not the fee.** Word3 was
  9.9e15 after tx 1 and 9.8e15 after tx 2 — decreasing by exactly the
  10^14 reservation per tx — and it matches the usage/quota views
  (`0xbfc28e79` and `0xbfd2385e`) after tx 2. The real tx's coincidence
  (its word3 equalled its fee, 87,122 gas × 1 gwei) does not hold for
  our txs and should not be relied on.
- **Event data word2 = `gasLimit × effective gas price`** for our txs
  (100000 × 1 gwei = 10^14). The real tx's word2 (453,066,306,250)
  does not fit this formula and remains UNKNOWN.
- **Event data word1 = tx nonce** (0 then 1) — confirmed.
- **`0xbfd2385e` returns `(remainingQuota, currentPeriod)`** — confirmed
  by agreement with `0xbfc28e79` and the event word3 after tx 2. This
  resolves the open question in the RE report §6.
- **`currentPeriod()` reads 20796 now**, vs 20860 in the RE report.
  The RE report's 20860 is inconsistent with a timestamp-derived
  period for 2026-12-09 (floor(unix/86400) = 20796); the discrepancy
  is unexplained — do not cite 20860 as the current period.

## Tool gap found — FIXED 2026-12-09 ~21:50 WIB (see task B)

`guard.py receipt` and `evidence.py` both printed the 0x53 payer as
UNCONFIRMED, saying the sponsor field "is not exposed by the RPC used
here". In fact the receipt JSON returned by this RPC **does** carry a
`"payer"` field (verified in all three warmup receipts). Both tools now
read `receipt["payer"]` directly and report it as the payer, with the
honest caveat that the field + the sponsor charge event + the quota-view
reads together are the proof, not the field alone. Verified:
`guard.py receipt 0xdf3f…` now shows payer FaucetSponsor;
`evidence.py` on `manifest-warmup.json` resolves 3/3 txs, sponsor-paid
total 0.000144 PHRS; `sh verify.sh` → ALL VERIFY CHECKS PASSED.

## What is still UNKNOWN

- The real rejection vector for a sponsored request: **both prime
  candidates tested and BOTH failed to reject** — bad context in
  `payerData` (tx 2) and `value = 1 wei` (tx 3, despite `willPay`
  reverting for word1=1 via `eth_call`). The node's derived context
  apparently does not carry the tx value into word1, or the node does
  not consult `willPay` with the field-derived context. No known
  rejection vector remains; a different idea is needed (quota
  exhaustion, a refused target, or the Quickstart's documented case).
- Event topic2 (20860) meaning; event word2 meaning for the real tx.
- The exact semantics of context words 3, 7, 8 and how the node builds
  the context from tx fields (word3's "amount" had no observable
  effect on `willPay` via `eth_call`).
- Why the TargetedSponsor's `willPay` panics (empty allowlist is the
  best guess, unconfirmed).
- Pool decrease between the RE reading (999.987730301) and now
  (999.986576469): 0.001153832 PHRS, larger than our two reservations
  (0.0002 PHRS) — other sponsored activity or pool mechanics; not
  attributable to our txs from the data in hand.

## Artifacts

- This file (`warmup.md`); snapshots `snapshot-20261209T144136Z.json`
  (before) and `snapshot-20261209T144339Z.json` (after txs 1–2),
  `snapshot-20261209T144745Z.json` (after tx 3, block 34258572);
  `manifest-warmup.json` + `evidence-warmup.md` / `evidence-warmup.json`
  (fee-attribution report for the three warmup txs).
- Raw send scripts (no key material in them; they read the EOA key file
  at runtime): deleted from /tmp after use. Result JSONs
  (`/tmp/warmup_valid.json`, `/tmp/warmup_rejected.json`,
  `/tmp/probe_value1.json`) retained; they hold only public data
  (hashes, receipts, raw tx hex). The probe script itself
  (`/tmp/probe_value1.py`) reads the EOA key file at runtime and never
  prints or writes key material.
