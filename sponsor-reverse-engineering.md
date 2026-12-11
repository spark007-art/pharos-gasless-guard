# Pharos Atlantic sponsor reverse-engineering

Date: 2026-12-09 (~21:20–22:00 WIB). Method: read-only RPC (`eth_getCode`,
`eth_call`, `eth_getStorageAt`, `eth_getTransactionByHash`,
`eth_getTransactionReceipt`) against `https://atlantic.dplabs-internal.com`,
plus a hand-written linear-sweep EVM disassembler and live `eth_call`
probing of every dispatcher selector. **No transaction was signed or sent.
No private key was used, copied, or stored.** Working files (disassembler,
bytecode, asm listings, probe scripts, raw RPC outputs) are in
`~/workspace/pharos-gasless/re/`.

## TL;DR

- **`willPay` is selector `0x1e0cf379` on both sponsors.** It takes one
  8-word (256-byte) PaymentContext and returns bool. Empirically, the
  FaucetSponsor approves any context with **word1 = 0, word2 = msg.sender,
  words 3–4 fitting in uint64**. No fee/quota gate was observable via
  `eth_call` (even absurd fees returned true).
- **The type-0x53 signing format is CRACKED** (verified by recovering the
  sender from a real sponsored tx's signature):
  `0x53 || rlp([chainId, nonce, maxPriorityFeePerGas, maxFeePerGas,
  gasLimit, to, value, data, accessList, payer, payerData])`.
- **Warmup step 1 (activation check): doable.** The FaucetSponsor does not
  gate on any per-address activation — `willPay` returns true for the EOA,
  A, B, C and for a previously-sponsored address. No sponsor-side activation
  step is needed for the faucet.
- **Warmup step 2 (valid sponsored tx): doable now** — the full tx format,
  signing payload, and a willPay-approved context shape are all known (see
  §5). Remaining risk is node-side behaviour not observable via `eth_call`
  (see §7).
- **TargetedSponsor's `willPay` currently panics** (`out-of-bounds access
  of an array or bytesN`) for every tested context — its allowlist/target
  array appears empty. Do not use it for warmup until that changes.

## 1. Contracts

| | FaucetSponsor (warmup) | TargetedSponsor (core) |
|---|---|---|
| Proxy | `0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356` | `0x78e4F60a08118F57b63f063bAC296cC38a4adA66` |
| Implementation | `0x26851c8d750ba93156cde8c84c5aabe46e45f585` (13,952 B) | `0x1c3eefb9ee179c385995600a75c0c33ed50ffdc7` (10,850 B) |
| Pattern | EIP-1967 proxy, UUPS (`UPGRADE_INTERFACE_VERSION()` = `"5.0.0"`, `proxiableUUID()` reverts when called via the proxy — expected, OZ `notDelegated`) | same |
| Owner (both) | `0x014de0228fbc3373add6c0d1c195a0e22495f4d5` | same |
| Vault/pool contract | `0x6971878d08a820dcd2ac83a879752788ade4f6c5` (balance 2,431.152162931 PHRS; itself an ERC-1967 proxy — its code contains the implementation slot constant) | same address |
| Sponsor's own PHRS balance | 0 | 0 (funds live in the vault/pool, not at the sponsor address — this is why `guard.py pool` reads 0 for both sponsors) |
| Pool remaining (`0x7b80889b`) | 999.987730301 PHRS | 999.99996395 PHRS |
| Enabled flag | true (1) | true (1) |

Storage (proxy slots, read via `eth_getStorageAt`):
- Faucet slot 0 (packed) =
  `0x0000000000000000000000000000000001518000000000002386f26fc1000001`:
  low byte `0x01` (enabled bool), next 8 bytes `0x002386f26fc10000` =
  10^16 wei = **0.01 PHRS (per-user per-period limit)**,
  next bytes `0x00015180` = **86400 (periodSeconds)**,
  plus one uint32 = 0 (purpose unknown).
- Faucet slot 1 = vault address `0x6971878d…`.
- Targeted slot 0 (packed) = bool `0x01` + vault address
  `0x6971878d…` (different layout — no period/limit fields; the targeted
  sponsor has no period functions).
- Slots 2–10 are zero on both.

## 2. Confirmed selectors

Resolved via the 4byte.directory / openchain signature databases, plus
keccak verification (`transferOwnership`) and live `eth_call` probing.
"Name" = database-resolved; "best guess" = inferred from behaviour and
explicitly marked as unconfirmed.

### Shared by both sponsors (17)

| Selector | Name / behaviour |
|---|---|
| `0x1e0cf379` | **willPay — CONFIRMED by behaviour** (see §3). 8-word context, returns bool. Name itself is not in any signature DB; the identification is behavioural, not from a DB hit. |
| `0x3a4c651f` | Returns bool `1`, takes no args. Best guess: `enabled()` / `isActive()` getter for the enabled flag (paired with `0x89a005be`). Name unconfirmed. |
| `0x485cc955` | `initialize(address,address)` |
| `0x4f1ef286` | `upgradeToAndCall(address,bytes)` |
| `0x516c49d9` | `claimWithdraw(address)` |
| `0x52d1902d` | `proxiableUUID()` (reverts via proxy — expected) |
| `0x6ea056a9` | `sweep(address,uint256)` |
| `0x715018a6` | `renounceOwnership()` |
| `0x7b103999` | Returns the vault address `0x6971878d…`. Best guess: `vault()` / `getVault()` / `pool()`. Name unconfirmed. |
| `0x7b80889b` | Returns remaining pool: ~999.9877 PHRS (faucet), ~999.99996 PHRS (targeted). Best guess: `poolBalance()` / `getPoolBalance()` / `availableBalance()`. Name unconfirmed. |
| `0x89a005be` | Owner-only setter taking a uint that must be 0 or 1 (reverts for 40, 20860; succeeds as owner for 0 and 1; reverts for non-owner). Best guess: `setPaused(bool)` / `setEnabled(bool)` / `setActive(bool)` — the on/off toggle paired with `0x3a4c651f`. Name unconfirmed. |
| `0x8da5cb5b` | `owner()` → `0x014de0228fbc3373add6c0d1c195a0e22495f4d5` |
| `0xad3cb1cc` | `UPGRADE_INTERFACE_VERSION()` → `"5.0.0"` |
| `0xb3423eec` | `requestWithdraw()` |
| `0xcc17faa0` | Reverts `"Insufficient balance"` when called (even as owner) with an address arg. Almost certainly a withdraw/release function (sponsor holds 0 PHRS, so any withdrawal reverts). Best guess: `withdraw(address)` / `releaseFunds(address)`. Name unconfirmed. |
| `0xe2d3274b` | `fundAndLock()` |
| `0xe80a1b3f` | Owner-only setter, 1 address arg, no return, succeeds as owner, reverts as non-owner and with no args. Best guess: the activation/allowlist setter — `activate(address)` / `addTarget(address)` / `whitelist(address)` / `authorize(address)`. Name unconfirmed. **This is the prime candidate for "activation", but only the owner can call it, and the faucet's `willPay` does not require the sender to be activated (see §4).** |

### FaucetSponsor only (10)

| Selector | Name / behaviour |
|---|---|
| `0x06040618` | `currentPeriod()` → **20860** |
| `0x08e46a69` | `setPeriodSeconds(uint32)` |
| `0x5d583631` | Returns 86400 (= periodSeconds). Best guess: an alias such as `getPeriodSeconds()` or a second duration (e.g. lock/withdrawal delay) that happens to equal 1 day. Name unconfirmed. |
| `0x84425102` | Returns 10^16 wei = 0.01 PHRS (the limit). Best guess: `limit()` / `getLimit()` / `maxSponsorship()`, paired with `setLimit`. Name unconfirmed. |
| `0xa467db7a` | `sweepStale(address[])` |
| `0xbfc28e79` | `(address)` → 2 words. For a never-sponsored address: `(0, 0)`. For the known sponsored sender `0x1b5c…`: **(20860, 87122000000000)** = (period, spent-in-period in wei). Best guess: `getUsage(address)` / `userUsage(address)` / `spentInPeriod(address)`. Name unconfirmed. |
| `0xbfd2385e` | `(address)` → 2 words `(X, 20860)`. Fresh address: X = 10^16 (the limit). Sponsored sender: X = 87122000000000 (the same spent value). Best guess: a quota view — most plausibly `(remainingQuota, currentPeriod)` where the arithmetic did not match a simple `limit − spent` (see §6 open questions), or `(effectiveSpent, currentPeriod)` returning the limit as a sentinel for fresh users. Name and exact semantics unconfirmed. |
| `0xdf1ad131` | `setLimit(uint96)` |
| `0xf2fde38b` | `transferOwnership(address)` (verified by keccak) |
| `0xf4514fa3` | `periodSeconds()` → 86400 |

### TargetedSponsor only (2)

| Selector | Name / behaviour |
|---|---|
| `0x2819f26b` | `(address)` → returns 0 for every tested address (A/B/C, EOA, the sponsored sender, the demo app, the token, both sponsors, the vault, zero). Best guess: a per-address flag/quota that is 0 everywhere tested, e.g. `isTarget(address)` → false or `targetQuota(address)` → 0. Consistent with the targeted allowlist being empty. Name unconfirmed. |
| `0xccaeb30b` | Reverts for all tested arg shapes (no args, 1 address, as owner and as zero address). Behaviour not identified. Name unknown. |

A naive PUSH4 scan of the bytecode returned 50–67 candidate selectors each;
that list was **not** trusted — the selectors above come from the actual
dispatcher (`DUP1, PUSH4 sel, EQ, PUSH2 dest, JUMPI` chains at the start of
each implementation), cross-checked by live `eth_call` probing.

## 3. willPay (`0x1e0cf379`) — the sponsor decision function

Takes a single 256-byte argument (8 words) and returns a bool. Evidence:

- It is the only function on either sponsor that requires exactly 8 words
  (all shorter/longer inputs revert with an ABI-decoding error).
- It is the only function whose return depends on `msg.sender` matching a
  context field (bytecode: `CALLER` cleaned and `SUB`-compared against a
  context address; mismatch → return false).
- Its body contains the charge routine that emits the sponsor event
  (topic0 `0x7aeb3a6f…` on the faucet, `0xb0cea34a…` on the targeted
  sponsor) and updates the per-user usage record.
- A realistic context returns **true** on the faucet; the real sponsored tx
  (§5) was paid by the faucet.

### Context field layout (types confirmed by ABI range-check boundaries; semantics are best guesses)

| Word | Offset | Type (confirmed) | Value in a valid context | Best-guess meaning |
|---|---|---|---|---|
| 1 | 0x04 | uint256, **must be 0** (any nonzero value, even 1, reverts) | 0 | tx value (sponsored txs carry no value) — consistent with the real tx having `value: 0`. Alternative: a token address that must be `address(0)` (native only). |
| 2 | 0x24 | address | sender address | sender — **must equal `msg.sender`**, otherwise returns false. |
| 3 | 0x44 | **uint64** (2^64−1 passes, 2^64 reverts) | e.g. 0 or 4,000,000 | amount being sponsored (the reclaim tx moved 4,000,000 token units; its context plausibly carried that here). |
| 4 | 0x64 | **uint64** (2^64−1 passes, 2^64 reverts) | e.g. 116241–200000 | gas limit. |
| 5 | 0x84 | uint256 | e.g. 10^9–2·10^9 | maxFeePerGas. |
| 6 | 0xa4 | uint256 | e.g. 0 | maxPriorityFeePerGas. |
| 7 | 0xc4 | uint256 | any (timestamps accepted) | deadline / valid-until (the code reads `TIMESTAMP` and does an equality check that can return true early). |
| 8 | 0xe4 | uint256 | any | nonce or second timestamp. |

Note: the context contains **no target field** — the faucet does not
restrict which contract you call. (That is also why the faucet is the right
sponsor for warmup.)

### Observed willPay behaviour (FaucetSponsor, via `eth_call`)

- All-zero context → **true**.
- Realistic context (word1=0, word2=sender=`msg.sender`, gas 116241–200000,
  maxFee 1–2 gwei) → **true** for the EOA, A, B, C, and the previously
  sponsored sender.
- word2 ≠ `msg.sender` → **false** (not a revert).
- word1 ≠ 0 → **revert** (any nonzero value, including 1).
- word3 or word4 ≥ 2^64 → **revert** (ABI range check).
- Words 5–8: no observable effect (even absurd values such as a
  2·10^24-wei implied fee returned true). **No fee/quota gate was
  observable via `eth_call`.** The fee is presumably computed from the real
  tx's gas usage at charge time, or enforced at the node level — see §6.

### TargetedSponsor willPay

Every realistic context panics with **`out-of-bounds access of an array or
bytesN`** (Solidity panic 0x32). Setting word1=1 changes it to a plain
revert (the word1==0 check fires first), and small values in words 3/4 do
not help. Interpretation: after the sender check, the targeted sponsor
indexes an array (its target allowlist) that appears to be **empty**, so any
access panics. The targeted sponsor therefore currently cannot approve any
sponsored tx that was tested. Do not use it for warmup.

## 4. Activation — what it is and is not

- There is **no observable on-chain activation gate on the FaucetSponsor**:
  `willPay` returns true for the EOA (never sponsored, nonce 0), for A/B/C
  (nonce 1, zero usage on the faucet), and for a previously sponsored
  address alike.
- The likely activation/allowlist setter is `0xe80a1b3f(address)` — but it is
  **owner-only** (the user cannot call it), and the faucet does not enforce
  it for `willPay` anyway.
- A/B/C each have nonce 1 but zero faucet usage, so their one transaction
  each was not a faucet-sponsored call. What that transaction was could not
  be retrieved — the explorer's API endpoint returns HTML, not JSON.
- Practical conclusion for warmup step 1: **the EOA is already usable with
  the FaucetSponsor; the "activation check" is satisfied by the faucet
  approving the EOA's context.** The first sponsored tx is, in effect, the
  activation. (For the TargetedSponsor, activation/allowlisting probably
  does matter — and its list looks empty — so warmup should use the
  FaucetSponsor.)

## 5. The type-0x53 sponsored transaction (decoded from a real one)

Real example: tx
`0x4710fb4b410d5656afe6a799aca154b8b98c8575cba97b923e2d970917c9e147`,
block 34256741, status success, gasUsed 76,322, effective gas price 1 gwei.

```json
{
  "type": "0x53",
  "chainId": "0xa8231",
  "from": "0x1b5c7b483471c687eda994730c2d352819e17200",
  "to": "0x72decea30f89e6a694e7c2c8f05c5240bc4803fc",
  "value": "0x0",
  "gas": "0x1c511",
  "gasPrice": "0x3b9aca00",
  "maxFeePerGas": "0x77359400",
  "maxPriorityFeePerGas": "0x0",
  "nonce": "0x28",
  "accessList": [],
  "payer": "0x0873e89858d3b08da1b7bd63a8846a12ffdb1356",
  "payerData": "0x",
  "input": "0xe1a2a66d...",
  "v": "0x1", "r": "0xb5a019d1...", "s": "0xa7608d7f..."
}
```

The target call was `reclaim((address,address,address,address,uint120,
uint48,uint48,uint48,uint16,uint16,address,uint256))` (selector
`0xe1a2a66d`, resolved via openchain) on contract
`0x72decea3…`, which moved 4,000,000 units of token `0x69d25acc…` to the
sender (visible as a `Transfer` log in the receipt). The receipt's `payer`
is the FaucetSponsor — the sponsor paid the gas.

### Signing payload — VERIFIED by signature recovery

The sender was recovered from the real tx's `(v, r, s)` for exactly one
candidate payload:

```
keccak256( 0x53 || rlp([ chainId, nonce, maxPriorityFeePerGas,
                         maxFeePerGas, gasLimit, to, value, data,
                         accessList, payer, payerData ]) )
```

i.e. the EIP-1559 signing payload with type byte `0x53` and `payer`,
`payerData` appended after `accessList`. `v` is the y-parity (0/1).
11 other candidate layouts (payer omitted, payer/payerData swapped or
nested, legacy gasPrice layout, no type prefix, plain 0x02, chainId last)
all recovered different addresses. **A sponsored tx can therefore be built
and signed with any secp256k1 signer** — no Quickstart needed for this.

### The sponsor event (what the charge routine logs)

FaucetSponsor, topic0
`0x7aeb3a6fc5527c1e9210b99d13a68b8456610b8d2d24aa64cf8ae060a911f372`
(signature not in 4byte/openchain; 608 candidate event signatures
brute-forced with keccak, no hit — name unknown):
- topic1 (indexed) = sender `0x1b5c…`
- topic2 (indexed) = **20860** = `currentPeriod()` at the time
- data word 1 = **40** = the sender's nonce (tx nonce was `0x28` = 40)
- data word 2 = **453,066,306,250** — meaning unknown (see §6)
- data word 3 = **87,122,000,000,000 wei** = the fee charged
  (= 87,122 gas × 1 gwei). The same value appears in the sender's usage
  record (`0xbfc28e79` → `(20860, 87122000000000)`).

Note the logged fee (87,122 gas) exceeds the receipt's `gasUsed` (76,322)
by **10,800 gas** — plausibly the sponsorship-verification overhead, but
unconfirmed.

TargetedSponsor emits a different charge event, topic0
`0xb0cea34ae7776e233b4853d167b84e1b3c2cf280c406f3686b704fe85a9cf47b`
(also unidentified). Both sponsors also emit the standard
`OwnershipTransferred(address,address)` (topic0 `0x8be0079c…`).

## 6. What is still UNKNOWN (honest list)

- The exact **names** of 13 selectors (marked "best guess" above):
  `0x1e0cf379` (willPay — behaviourally confirmed, name unconfirmed),
  `0x3a4c651f`, `0x5d583631`, `0x7b103999`, `0x7b80889b`, `0x84425102`,
  `0x89a005be`, `0xbfc28e79`, `0xbfd2385e`, `0xcc17faa0`, `0xe80a1b3f`,
  `0x2819f26b`, `0xccaeb30b`. The semantic labels for the 8 context words
  (value/sender/amount/gasLimit/maxFee/maxPriority/deadline/nonce) are
  best guesses consistent with the observed types and the real tx — the
  types and the gates are confirmed, the labels are not.
- The **meaning of the charge event's data word 2** (453,066,306,250) and
  of the +10,800 gas between the logged fee and the receipt's gasUsed.
- The **exact semantics of `0xbfd2385e`** (its first word is the 0.01-PHRS
  limit for fresh users and the spent amount for the sponsored sender; a
  simple `limit − spent` does not reproduce the sponsored sender's value,
  so the formula is not the obvious one).
- **How/if the node enforces per-user quota or fees.** `willPay` returns
  true even for absurd implied fees via `eth_call`, so any enforcement
  happens with real-tx data (actual gas used × gas price) or at the node
  level — not observable without submitting a real sponsored tx.
- **Why the TargetedSponsor's `willPay` panics** — most likely an empty
  target allowlist, but the exact array and index are not identified.
- The **A/B/C first transactions** (nonce 1 each) — the explorer API
  returns HTML, not JSON, so their history could not be retrieved.
- The **vault's implementation** (the vault at `0x6971878d…` is itself a
  proxy; its implementation address was not resolved) and the exact
  top-up/withdraw flow (`fundAndLock`, `requestWithdraw`, `claimWithdraw`,
  `sweep`, `sweepStale`) — not needed for warmup.
- `debug_traceTransaction` / `debug_traceCall` are **not available** on the
  public RPC endpoint, so no execution traces could be obtained.

## 7. Warmup verdict

- **Step 1 — activation check: DONE / not needed.** The EOA's context is
  approved by the FaucetSponsor's `willPay` (verified live via `eth_call`
  with `from` = EOA). No sponsor-side activation call is required for the
  faucet. (Do not use the TargetedSponsor for warmup — its `willPay`
  panics.)
- **Step 2 — valid sponsored tx: READY TO ATTEMPT.** All pieces are known:
  tx fields (type 0x53, `payer` = FaucetSponsor, `payerData` = `0x`),
  signing payload (verified by signature recovery), a willPay-approved
  context shape (word1 = 0, word2 = sender, words 3–4 < 2^64, gas
  ~116k–200k, maxFee ~1–2 gwei, maxPriority 0), and a known-good target
  contract (`0x72decea3…`, the demo app from the real sponsored tx).
  Suggested first attempt (needs the user's go-ahead and key — **not**
  done here): a sponsored call from the EOA to a trivial/known-good
  target with `value` 0, gas ~200,000, maxFeePerGas 2 gwei,
  maxPriorityFeePerGas 0, `payer` = FaucetSponsor, `payerData` = `0x`.
  If the node rejects it, the rejection reason will reveal any remaining
  node-side rule (quota, target, or context-field mapping).

## Appendix — quota numbers (live, 2026-12-09)

- `periodSeconds()` = 86400 (1 day); `currentPeriod()` = 20860.
- Per-user per-period limit = 0.01 PHRS (10^16 wei), settable via
  `setLimit(uint96)`.
- Known sponsored sender `0x1b5c…`: usage `(period 20860, spent
  87,122,000,000,000 wei)` — exactly the fee of the real sponsored tx.
- Pool remaining: faucet 999.987730301 PHRS, targeted 999.99996395 PHRS
  (each presumably allocated 1000 PHRS from the vault's 2,431.15 PHRS).
