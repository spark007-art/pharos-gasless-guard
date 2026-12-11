# Fee-attribution report — Pharos Build Gasless (Track 2)

Generated: 2026-12-09T14:27:03Z | Network: Pharos Atlantic Testnet (chain 688689)
Manifest: `manifest-example.json` | RPC: https://atlantic.dplabs-internal.com
Snapshots available: 4

## Transactions

### example-legacy — `0x152134be3a16fbaacd7b1e55ddc952d1c79a4f4574c99c30aa03dcb2190616dd`

- block: 34256207 | status: **SUCCESS** | type: 0x0 legacy
- from: `0x6378d100db94ba95d0fa0e50bdab3fed01dc26e7` (`untracked address`)
- to: `0x76c9cf548b4179f8901cda1f8623568b58215e62` | value: 0 wei | nonce: 32777
- gasUsed: 119859 | gas price: 1000000000 wei
- **total fee: 0.000120 PHRS**
- **who paid: sender 0x6378d100db94ba95d0fa0e50bdab3fed01dc26e7**
- Normal (non-sponsored) transaction: the sender paid the fee.

#### Before / after (nearest bracketing snapshots)

- before: none available
- after: snapshot-20261209T140649Z.json (block 34256275)
- NOTE: No snapshot pair brackets this tx block — take a snapshot before and after the evidence txs so the before/after comparison exists.

### example-recent — `0x19af3b4713704500cd2d4be9d1294e6303aa8a2d4e4e7e6199d0f1b9d22013d9`

- block: 34257399 | status: **FAILED** | type: 0x2 EIP-1559
- from: `0x322be90c46b98928ff5bd808ae8f05a029eb1e7d` (`untracked address`)
- to: `0x3d21c84fd0dd6926046d297f89433bb4fc817e6b` | value: 0 wei | nonce: 44
- gasUsed: 46768 | gas price: 1000000001 wei
- **total fee: 0.000047 PHRS**
- **who paid: sender 0x322be90c46b98928ff5bd808ae8f05a029eb1e7d**
- Normal (non-sponsored) transaction: the sender paid the fee. The tx FAILED but the fee is still charged to the payer. For a sponsored tx, an application-level revert still consumes sponsor quota per the challenge rules — confirm against quota records, not the receipt alone.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T142116Z.json (block 34257139)
- after: none available
- NOTE: No snapshot pair brackets this tx block — take a snapshot before and after the evidence txs so the before/after comparison exists.

## Reconciliation

- Sender-paid fees (normal txs): **0.000167 PHRS**
- Sponsor-claimed fees (type 0x53, payer UNCONFIRMED without quota/settlement records): **0.000000 PHRS**

Per sender:

- `0x6378d100db94ba95d0fa0e50bdab3fed01dc26e7` (untracked): 1 tx(s), total fee 0.000120 PHRS
- `0x322be90c46b98928ff5bd808ae8f05a029eb1e7d` (untracked): 1 tx(s), total fee 0.000047 PHRS

## Snapshot period summary (block 34256275 -> 34257139)

From `snapshot-20261209T140649Z.json` to `snapshot-20261209T142116Z.json`. Deltas cover ALL activity in the period, not just the listed txs — do not attribute a whole-period delta to a single tx.

| Account | Delta (PHRS) | Nonce |
|---|---|---|
| Account A | +0.000000 | 1 -> 1 |
| Account B | +0.000000 | 1 -> 1 |
| Account C | +0.000000 | 1 -> 1 |
| Warmup wallet (user EOA) | +0.050000 | 0 -> 0 |
| FaucetSponsor | +0.000000 | 1 -> 1 |
| TargetedSponsor | +0.000000 | 1 -> 1 |

## Honest limits

- Real per-account quota numbers are unpublished; this report reconciles PHRS balances and nonces only, not sponsor quotas.
- For type 0x53, the payer stays UNCONFIRMED until sponsor quota reads and settlement records are attached. The receipt alone is not proof.
- Sponsor contracts hold 0 PHRS at their own addresses; their funding lives in a separate pool/vault whose address is unpublished. Sponsor-address balance deltas are reported as-is and prove nothing about quota.
- A snapshot in the same block as a tx is not used as 'before' or 'after': it cannot be ordered reliably against the tx.

