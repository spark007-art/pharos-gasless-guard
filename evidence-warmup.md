# Fee-attribution report — Pharos Build Gasless (Track 2)

Generated: 2026-12-09T14:48:27Z | Network: Pharos Atlantic Testnet (chain 688689)
Manifest: `manifest-warmup.json` | RPC: https://atlantic.dplabs-internal.com
Snapshots available: 8

## Transactions

### warmup-rejected — `0x5f4cffa304691cbcceb6c2f6112400bd5bf4ecb5d9a2519e32b5635edefcba76`

- block: 34258308 | status: **SUCCESS** | type: 0x53 sponsored
- from: `0xad93b068d752c69e93eccfca292e1d761bcf8954` (`untracked address`)
- to: `0xad93b068d752c69e93eccfca292e1d761bcf8954` | value: 0 wei | nonce: 1
- gasUsed: 43140 | gas price: 1000000000 wei
- **total fee: 0.000043 PHRS**
- **who paid: sponsor 0x0873e89858d3b08da1b7bd63a8846a12ffdb1356**
- Type 0x53 is a native sponsored transaction. The receipt JSON carries a payer field, and it names this sponsor. The field alone is not sufficient proof (challenge rule): corroborate with (1) the sponsor charge event in the receipt logs, (2) sponsor quota reads before and after this tx, (3) the willPay outcome for this tx's PaymentContext. Vault-balance change alone is not sufficient evidence.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144136Z.json (block 34258245)
- after: snapshot-20261209T144339Z.json (block 34258344)

| Account | Before (PHRS) | After (PHRS) | Delta (PHRS) | Nonce | Flag |
|---|---|---|---|---|---|
| Account A | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Account B | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Account C | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Warmup wallet (user EOA) | 0.050000 | 0.050000 | +0.000000 | 0 -> 2 | CONSISTENT with sponsor-paid (sender lost only the value sent) |
| FaucetSponsor | 0.000000 | 0.000000 | +0.000000 | 1 -> 1 |  |
| TargetedSponsor | 0.000000 | 0.000000 | +0.000000 | 1 -> 1 |  |

### warmup-rejection-probe-value1 — `0xfa0dc1b40dd5ba3fdceb8368cb2f468dd871e5c1017a36c939a08017356ef948`

- block: 34258538 | status: **SUCCESS** | type: 0x53 sponsored
- from: `0xad93b068d752c69e93eccfca292e1d761bcf8954` (`untracked address`)
- to: `0xad93b068d752c69e93eccfca292e1d761bcf8954` | value: 1 wei | nonce: 2
- gasUsed: 41995 | gas price: 1000000000 wei
- **total fee: 0.000042 PHRS**
- **who paid: sponsor 0x0873e89858d3b08da1b7bd63a8846a12ffdb1356**
- Type 0x53 is a native sponsored transaction. The receipt JSON carries a payer field, and it names this sponsor. The field alone is not sufficient proof (challenge rule): corroborate with (1) the sponsor charge event in the receipt logs, (2) sponsor quota reads before and after this tx, (3) the willPay outcome for this tx's PaymentContext. Vault-balance change alone is not sufficient evidence.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144339Z.json (block 34258344)
- after: snapshot-20261209T144745Z.json (block 34258572)

| Account | Before (PHRS) | After (PHRS) | Delta (PHRS) | Nonce | Flag |
|---|---|---|---|---|---|
| Account A | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Account B | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Account C | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Warmup wallet (user EOA) | 0.050000 | 0.050000 | +0.000000 | 2 -> 3 | CHECK: sender balance moved by more/less than the value sent — the sponsor may NOT have paid the fee, or other txs happened between these snapshots; confirm against quota records |
| FaucetSponsor | 0.000000 | 0.000000 | +0.000000 | 1 -> 1 |  |
| TargetedSponsor | 0.000000 | 0.000000 | +0.000000 | 1 -> 1 |  |

### warmup-valid — `0xdf3f05da530cff79c0f6b81cf6596daa56b553716b91c7e0bbd45d626f9c8f91`

- block: 34258290 | status: **SUCCESS** | type: 0x53 sponsored
- from: `0xad93b068d752c69e93eccfca292e1d761bcf8954` (`untracked address`)
- to: `0xad93b068d752c69e93eccfca292e1d761bcf8954` | value: 0 wei | nonce: 0
- gasUsed: 58730 | gas price: 1000000000 wei
- **total fee: 0.000059 PHRS**
- **who paid: sponsor 0x0873e89858d3b08da1b7bd63a8846a12ffdb1356**
- Type 0x53 is a native sponsored transaction. The receipt JSON carries a payer field, and it names this sponsor. The field alone is not sufficient proof (challenge rule): corroborate with (1) the sponsor charge event in the receipt logs, (2) sponsor quota reads before and after this tx, (3) the willPay outcome for this tx's PaymentContext. Vault-balance change alone is not sufficient evidence.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144136Z.json (block 34258245)
- after: snapshot-20261209T144339Z.json (block 34258344)

| Account | Before (PHRS) | After (PHRS) | Delta (PHRS) | Nonce | Flag |
|---|---|---|---|---|---|
| Account A | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Account B | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Account C | 0.019979 | 0.019979 | +0.000000 | 1 -> 1 |  |
| Warmup wallet (user EOA) | 0.050000 | 0.050000 | +0.000000 | 0 -> 2 | CONSISTENT with sponsor-paid (sender lost only the value sent) |
| FaucetSponsor | 0.000000 | 0.000000 | +0.000000 | 1 -> 1 |  |
| TargetedSponsor | 0.000000 | 0.000000 | +0.000000 | 1 -> 1 |  |

## Reconciliation

- Sender-paid fees (normal txs): **0.000000 PHRS**
- Sponsor-paid fees (type 0x53, receipt payer field — corroborate with quota/settlement records): **0.000144 PHRS**

Per sender:

- `0xad93b068d752c69e93eccfca292e1d761bcf8954` (untracked): 3 tx(s), total fee 0.000144 PHRS

## Snapshot period summary (block 34256275 -> 34258572)

From `snapshot-20261209T140649Z.json` to `snapshot-20261209T144745Z.json`. Deltas cover ALL activity in the period, not just the listed txs — do not attribute a whole-period delta to a single tx.

| Account | Delta (PHRS) | Nonce |
|---|---|---|
| Account A | +0.000000 | 1 -> 1 |
| Account B | +0.000000 | 1 -> 1 |
| Account C | +0.000000 | 1 -> 1 |
| Warmup wallet (user EOA) | +0.050000 | 0 -> 3 |
| FaucetSponsor | +0.000000 | 1 -> 1 |
| TargetedSponsor | +0.000000 | 1 -> 1 |

## Honest limits

- Real per-account quota numbers are unpublished; this report reconciles PHRS balances and nonces only, not sponsor quotas.
- For type 0x53, the receipt payer field names the sponsor; the field alone is not proof — quota reads and settlement records are the corroboration.
- Sponsor contracts hold 0 PHRS at their own addresses; their funding lives in a separate pool/vault whose address is unpublished. Sponsor-address balance deltas are reported as-is and prove nothing about quota.
- A snapshot in the same block as a tx is not used as 'before' or 'after': it cannot be ordered reliably against the tx.

