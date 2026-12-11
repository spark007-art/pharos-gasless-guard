# Pharos Gasless Guard — Track 2 (Preflight Guard / Diagnostics / Pool Monitor)

A read-only CLI for the **Build Gasless on Pharos** developer challenge
(Pharos Atlantic Testnet, chain ID 688689). It answers the three questions
builders keep hitting before they send a sponsored transaction:

1. **Are the sponsor pools and the assigned A/B/C accounts still funded?**
   (`pool`)
2. **Who actually paid for a transaction, and how much?** (`receipt`)
3. **Will this call fail before it is even sent?** (`check`)

It also writes timestamped balance/nonce snapshots (`snapshot`) for the
submission's required account/quota evidence.

**Read-only by design.** The tool never signs, sends, or simulates a
state-changing transaction. It holds no private keys, reads no `.env`
file, and needs no wallet. All data comes from public Atlantic JSON-RPC.

## Setup

- Python 3 (standard library only — `urllib`, `json`, `argparse`). No
  dependencies, nothing to install.
- Optional: set `PHAROS_RPC` to use a different Atlantic endpoint, or pass
  `--rpc <url>` to any command. Default:
  `https://atlantic.dplabs-internal.com`

```sh
python3 guard.py --help
```

## Usage

### `pool` — sponsor and account balances

```sh
python3 guard.py pool
```

Real output (live, 2026-12-09, block ~34,256,3xx):

```
Pharos Atlantic (chain 688689) — sponsor / account pool
RPC: https://atlantic.dplabs-internal.com
Depletion tripwire: below 0.01 PHRS (PLACEHOLDER — real quotas unpublished until Quickstart)

FaucetSponsor (warmup)           0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356
  balance: 0.000000 PHRS   nonce: 1  <-- LOW (below placeholder tripwire)
TargetedSponsor (core)           0x78e4F60a08118F57b63f063bAC296cC38a4adA66
  balance: 0.000000 PHRS   nonce: 1  <-- LOW (below placeholder tripwire)
Account A (authorized)           0x363B5FB560def98038d2450815be2216378453d4
  balance: 0.019979 PHRS   nonce: 1
Account B (authorized, control)  0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34
  balance: 0.019979 PHRS   nonce: 1
Account C (zero quota)           0xb5171Df8206182d3d426F8978154C379B1dc4277
  balance: 0.019979 PHRS   nonce: 1
Warmup wallet (user EOA)         0xAD93B068D752C69e93ECCFCa292e1d761bcF8954
  balance: 0.000000 PHRS   nonce: 0  <-- LOW (below placeholder tripwire)

WARNING: 3 address(es) below the placeholder tripwire: FaucetSponsor (warmup), TargetedSponsor (core), Warmup wallet (user EOA)
This is a tripwire alert, NOT a quota reading — real quota numbers are still unpublished.
```

**Finding worth knowing:** both sponsor contracts hold **0 PHRS at their
own addresses** (nonce 1 each — they exist and have transacted once).
Their funding therefore lives in a separate pool/vault contract, not in
the sponsor's own balance. Monitoring the sponsor address balance alone
will always read zero; the real pool address is unknown until the
Quickstart publishes it. This matches the challenge rule that
vault-balance change alone is not sufficient fee-attribution evidence.

A/B/C each hold **0.019979 PHRS, nonce 1** — consistent with the
"funded + pre-activated, small diagnostic gas balance" description.
The warmup wallet (user EOA) holds **0 PHRS, nonce 0** — it needs
faucet PHRS before it can pay for anything itself.

### `receipt <txhash>` — who paid, and how much

```sh
python3 guard.py receipt 0x152134be3a16fbaacd7b1e55ddc952d1c79a4f4574c99c30aa03dcb2190616dd
```

Real output (live, block 34256207):

```
Transaction 0x152134be3a16fbaacd7b1e55ddc952d1c79a4f4574c99c30aa03dcb2190616dd
  block:        34256207
  status:       SUCCESS (1)
  type:         0 legacy
  from:         0x6378d100db94ba95d0fa0e50bdab3fed01dc26e7
  to:           0x76c9cf548b4179f8901cda1f8623568b58215e62
  value:        0 wei
  gasUsed:      119859
  gas price:    1000000000 wei
  total fee:    0.000120 PHRS

Fee attribution: normal type 0x0 transaction — the sender (0x6378d100db94ba95d0fa0e50bdab3fed01dc26e7) paid the fee.
```

For a type `0x53` (sponsored) transaction the tool prints the fee the
same way, then states explicitly that **the receipt alone does not prove
the sponsor paid** — sponsor quota / settlement records are required
too — and that the sponsor field is not exposed by the RPC used here.
The 0x53 branch is implemented but has no live example yet: no
sponsored transaction is known on Atlantic at the time of writing, and
we do not fabricate one.

Error handling (tested live): a malformed hash exits 2 with a clear
message; an unknown hash exits 1 ("not found on Atlantic"); a pending
transaction (no receipt yet) prints its pending state instead of
crashing.

### `check` — preflight checks for a planned call

```sh
python3 guard.py check --from <addr> --to <addr> [--value WEI] [--gas-limit N] [--data HEX] [--max-fee-per-gas WEI]
```

Each check prints `PASS`, `WARN`, or `FAIL` with a one-line explanation.
Exit code is 1 only when a hard check fails; warnings exit 0.

PASS case (live):

```
Preflight check: 0x363B5FB560def98038d2450815be2216378453d4 -> 0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356
RPC: https://atlantic.dplabs-internal.com | chain 688689 | block 34256312

[PASS] chain id is 688689 (expected 688689)
[PASS] sender balance 0.019979 PHRS vs worst-case cost 0.001000 PHRS (gasLimit 100000 x 10000000000 wei + value 0 wei)
[PASS] gas limit 100000 vs block gas limit 1000000000
[PASS] gas limit 100000 covers the 21000 intrinsic minimum
[PASS] value is 0 wei — zero, fine for a sponsored call
[PASS] target 0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356 has deployed code (contract)
[PASS] sender nonce is 1 (informational — include it when signing)

RESULT: all preflight checks PASS. (This does not guarantee the sponsor will approve a 0x53 request — sponsor policy and the unpublished PaymentContext fields decide that.)
```

FAIL case (live — warmup wallet with 0 PHRS):

```
[PASS] chain id is 688689 (expected 688689)
[FAIL] sender balance 0.000000 PHRS vs worst-case cost 0.001000 PHRS (gasLimit 100000 x 10000000000 wei + value 0 wei)
...
RESULT: 1 check(s) FAILED — do not send as-is.
```

WARN case (live — nonzero value on a sponsored-style call):

```
[WARN] value is 1000 wei — NONZERO: the challenge treats an unauthorized nonzero value as a boundary case — confirm it is permitted before sending
...
RESULT: all hard checks PASS with 1 warning(s) — review the warning(s) before sending.
```

An oversized gas limit (2,000,000,000 vs the block limit of
1,000,000,000) fails two checks at once — gas limit vs block limit,
and worst-case cost vs balance — as it should.

### `snapshot` — timestamped evidence for the submission

```sh
python3 guard.py snapshot
```

Writes `snapshots/snapshot-<UTC-timestamp>.json` with balances (wei and
PHRS) and nonces for A/B/C, the warmup wallet, and both sponsors, plus
the block number. Real example (`snapshots/snapshot-20261209T140807Z.json`,
block 34256366):

```json
{
  "tool": "pharos-gasless-guard snapshot",
  "network": "Pharos Atlantic Testnet",
  "chain_id": 688689,
  "rpc": "https://atlantic.dplabs-internal.com",
  "timestamp_utc": "2026-12-09T14:08:07Z",
  "block": 34256366,
  "accounts": {
    "Account A": {"address": "0x363B5FB560def98038d2450815be2216378453d4",
                  "balance_wei": "19979000000000000", "balance_phrs": 0.019979, "nonce": 1},
    "Account B": {"address": "0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34",
                  "balance_wei": "19979000000000000", "balance_phrs": 0.019979, "nonce": 1},
    "Account C": {"address": "0xb5171Df8206182d3d426F8978154C379B1dc4277",
                  "balance_wei": "19979000000000000", "balance_phrs": 0.019979, "nonce": 1},
    "Warmup wallet (user EOA)": {"address": "0xAD93B068D752C69e93ECCFCa292e1d761bcF8954",
                  "balance_wei": "0", "balance_phrs": 0.0, "nonce": 0},
    "FaucetSponsor": {"address": "0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356",
                  "balance_wei": "0", "balance_phrs": 0.0, "nonce": 1},
    "TargetedSponsor": {"address": "0x78e4F60a08118F57b63f063bAC296cC38a4adA66",
                  "balance_wei": "0", "balance_phrs": 0.0, "nonce": 1}
  }
}
```

Take a snapshot before testing and after, and the pair documents the
initial account/quota state the submission form asks for.

## Evidence pack

`evidence.py` turns a manifest of labeled transactions into the
submission's fee-attribution report — per tx: block, status, type,
gasUsed, gas price, total fee in PHRS, sender, and who paid — plus
before/after balances and nonces from the nearest snapshots bracketing
each tx block, with quota-consumption flags. It writes both
`evidence-report.md` (human-readable) and `evidence-report.json`
(structured data).

```sh
python3 evidence.py --manifest manifest.json
# outputs: evidence-report.md, evidence-report.json
```

Manifest format (JSON object, label -> 0x tx hash; keys starting with
`_` are ignored):

```json
{
  "boundary-A": "0x...",
  "boundary-B": "0x...",
  "control-B":  "0x...",
  "rejected":   "0x..."
}
```

Demo with real Atlantic transactions (tool demonstration only — these
are ordinary chain activity, NOT boundary cases and NOT the Account B
control tx):

```sh
python3 evidence.py --manifest manifest-example.json
```

`manifest-example.json` holds two live-verified txs: `0x152134be…0616dd`
(block 34256207, legacy, SUCCESS) and `0x19af3b47…2013d9` (block
34257399, type 0x2, FAILED — the fee is still charged on a failed tx).
The example report shows the honest gaps: neither tx is bracketed by a
before/after snapshot pair yet, so the report says so instead of
guessing.

For a type `0x53` transaction the report states explicitly that the
receipt alone does **not** prove the sponsor paid, lists the extra
evidence the challenge rules require (sponsor quota reads before/after,
settlement records, the `willPay` outcome), and keeps the payer
UNCONFIRMED until that evidence is attached. A snapshot in the same
block as a tx is never used as before/after — it cannot be ordered
against the tx.

`EVIDENCE.md` is the submission checklist (warmup, boundary cases A/B,
optional bonus C, Account B control tx, snapshots, fee-attribution
write-up, repo, form) with each item marked TODO / PARTIAL / DONE and
the exact artifact it needs, plus the fee-attribution write-up skeleton
with honest `[PLACEHOLDER]`s for anything still unknown (real quota
numbers, 0x53 construction, sponsor ABI). Nothing is marked DONE until
its artifact exists and is verified on-chain.

## Reproduce everything

```sh
sh verify.sh
```

Runs `pool`, `snapshot`, a `receipt` parse of a real confirmed Atlantic
transaction (block 34256207), and a `check` PASS case, then prints
`ALL VERIFY CHECKS PASSED`. Tested live 2026-12-09 — all four stages
pass against the public RPC.

## Known limits (honest)

- **Activation check — not implemented.** The one-time on-chain
  activation mechanism is unpublished (no contract address or function
  name on the challenge page or in the public docs). `check` verifies
  balance, gas, nonce, chain, and target code, but cannot tell you
  whether an address is "activated" for sponsorship. This is the first
  thing to fill in when the Quickstart arrives.
- **Type 0x53 construction — not implemented.** How to build and sign
  a native sponsored transaction is unpublished. The tool parses 0x53
  receipts when they exist, but cannot create one. No 0x53 transaction
  is known on Atlantic yet, so the 0x53 receipt branch is untested
  against live data.
- **PaymentContext fields — unknown.** The 8-field interface is named
  on the challenge page but its fields are not listed anywhere public.
  Nothing in this tool guesses them.
- **Sponsor ABIs — unknown.** Neither sponsor contract has verified
  source on the explorer, so no `willPay` calls are made or decoded.
  The pool monitor therefore reports on-chain balances only, and it
  says so when the sponsor balance is zero.
- **Quota numbers — unknown.** The depletion tripwire (0.01 PHRS) is a
  clearly-marked placeholder. Real per-account quotas are unpublished;
  replace the constant when the Quickstart gives real numbers.
- **Faucet — untested.** The warmup wallet holds 0 PHRS; the tool
  detects that and fails the balance check, but it does not claim
  faucet PHRS for you.

## Files

| File | What it is |
|---|---|
| `guard.py` | The CLI (Python 3 stdlib only) |
| `evidence.py` | Fee-attribution report from a tx manifest (Python 3 stdlib only) |
| `manifest-example.json` | Example manifest with two real Atlantic txs (demo only) |
| `EVIDENCE.md` | Submission checklist + fee-attribution write-up skeleton |
| `evidence-report.md` / `evidence-report.json` | Generated fee-attribution reports (from the real manifest when it exists) |
| `verify.sh` | Reproducible live check: `pool` + `snapshot` + `receipt` + `check` |
| `README.md` | This file |
| `snapshots/` | Timestamped JSON balance/nonce snapshots (submission evidence) |

## Safety

- No private keys anywhere in this directory, in any file. The only
  addresses embedded are public: the two sponsors, accounts A/B/C, and
  the warmup wallet.
- No `.env`, no secrets, nothing to rotate. Safe to publish as-is.
- Read-only RPC: the tool makes `eth_*` read calls only.
