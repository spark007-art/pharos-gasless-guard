# Fee-attribution report — Pharos Build Gasless (Track 2)

Generated: 2026-12-13T17:44:19Z | Network: Pharos Atlantic Testnet (chain 688689)
Manifest: `manifest-step2.json` | RPC: https://atlantic.dplabs-internal.com
Snapshots available: 9

## Transactions

### boundary-A-c-spoof — `0x3f48db3fca62364ba49b653a00cf502f6f26fa6cccf64487eacba9e820fd57d3`

- block: 34575196 | status: **FAILED** | type: 0x53 sponsored
- from: `0xb5171df8206182d3d426f8978154c379b1dc4277` (`Account C`)
- to: `0x8c8bd92385a2945b1c9dc3e6e33b4b24e09c0983` | value: 0 wei | nonce: 1
- gasUsed: 29120 | gas price: 1000000000 wei
- **total fee: 0.000029 PHRS**
- **who paid: sender 0xb5171df8206182d3d426f8978154c379b1dc4277 (sponsor 0xfa219f1493d5ee63cebc266327e40f0a299d431b DECLINED)**
- Type 0x53, but the sponsor declined: sender balance delta across block 34575196 is -29120000000000 wei = -fee (value not transferred on decline), and no sponsor log is in the receipt. The receipt payer field alone would misattribute this fee to the sponsor. The tx FAILED at the sponsor decline; the target never ran and no quota was consumed.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144829Z.json (block 34258598)
- after: none available
- NOTE: No snapshot pair brackets this tx block — take a snapshot before and after the evidence txs so the before/after comparison exists.

### boundary-A-a-tamper — `0xaec2970672c1c1a55270d19a79ddcda58093f321eaf6a3eac0d8d17a832fe277`

- block: 34575223 | status: **FAILED** | type: 0x53 sponsored
- from: `0x363b5fb560def98038d2450815be2216378453d4` (`Account A`)
- to: `0x8c8bd92385a2945b1c9dc3e6e33b4b24e09c0983` | value: 1 wei | nonce: 1
- gasUsed: 27399 | gas price: 1000000000 wei
- **total fee: 0.000027 PHRS**
- **who paid: sender 0x363b5fb560def98038d2450815be2216378453d4 (sponsor 0xfa219f1493d5ee63cebc266327e40f0a299d431b DECLINED)**
- Type 0x53, but the sponsor declined: sender balance delta across block 34575223 is -27399000000000 wei = -fee (value not transferred on decline), and no sponsor log is in the receipt. The receipt payer field alone would misattribute this fee to the sponsor. The tx FAILED at the sponsor decline; the target never ran and no quota was consumed.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144829Z.json (block 34258598)
- after: none available
- NOTE: No snapshot pair brackets this tx block — take a snapshot before and after the evidence txs so the before/after comparison exists.

### control-B — `0xa721b0af683535df6901955052cdc938f8fd2d64fbf560e0e14fd9cb033f178b`

- block: 34575244 | status: **SUCCESS** | type: 0x53 sponsored
- from: `0x8a0d753a2081efc7bbb8a8b2391d37090d258b34` (`Account B`)
- to: `0x8c8bd92385a2945b1c9dc3e6e33b4b24e09c0983` | value: 0 wei | nonce: 1
- gasUsed: 34266 | gas price: 1000000000 wei
- **total fee: 0.000034 PHRS**
- **who paid: sponsor 0xfa219f1493d5ee63cebc266327e40f0a299d431b**
- Type 0x53 sponsored transaction, approved: sender balance delta across block 34575244 is 0 wei (value only, fee 34266000000000 wei not charged to sender), 1 sponsor log(s) in receipt. Corroborate with sponsor quota reads before/after; vault-balance change alone is not sufficient evidence.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144829Z.json (block 34258598)
- after: none available
- NOTE: No snapshot pair brackets this tx block — take a snapshot before and after the evidence txs so the before/after comparison exists.

### boundary-B-a-revert — `0x337777c387f902214eed522fd03e728a55fce429b95d592a5985a693a900fef5`

- block: 34575268 | status: **FAILED** | type: 0x53 sponsored
- from: `0x363b5fb560def98038d2450815be2216378453d4` (`Account A`)
- to: `0x8c8bd92385a2945b1c9dc3e6e33b4b24e09c0983` | value: 0 wei | nonce: 2
- gasUsed: 34233 | gas price: 1000000000 wei
- **total fee: 0.000034 PHRS**
- **who paid: sponsor 0xfa219f1493d5ee63cebc266327e40f0a299d431b**
- Type 0x53 sponsored transaction, approved: sender balance delta across block 34575268 is 0 wei (value only, fee 34233000000000 wei not charged to sender), 1 sponsor log(s) in receipt. Corroborate with sponsor quota reads before/after; vault-balance change alone is not sufficient evidence. The tx FAILED after approval (target revert): the fee is still charged to the sponsor and quota stays consumed — confirm against quota records.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144829Z.json (block 34258598)
- after: none available
- NOTE: No snapshot pair brackets this tx block — take a snapshot before and after the evidence txs so the before/after comparison exists.

### boundary-B-a-direct-willpay — `0x2f897f3bd517aa7549ef4a212a493c826ae62e0e209fb7aaf358522c6649b34d`

- block: 34575279 | status: **SUCCESS** | type: 0x2 EIP-1559
- from: `0x363b5fb560def98038d2450815be2216378453d4` (`Account A`)
- to: `0xfa219f1493d5ee63cebc266327e40f0a299d431b` | value: 0 wei | nonce: 3
- gasUsed: 29950 | gas price: 1000000000 wei
- **total fee: 0.000030 PHRS**
- **who paid: sender 0x363b5fb560def98038d2450815be2216378453d4**
- Normal (non-sponsored) transaction: the sender paid the fee.

#### Before / after (nearest bracketing snapshots)

- before: snapshot-20261209T144829Z.json (block 34258598)
- after: none available
- NOTE: No snapshot pair brackets this tx block — take a snapshot before and after the evidence txs so the before/after comparison exists.

## Reconciliation

- Sender-paid fees (normal txs): **0.000030 PHRS**
- Sponsor-paid fees (type 0x53, receipt payer field — corroborate with quota/settlement records): **0.000125 PHRS**

Per sender:

- `0xb5171df8206182d3d426f8978154c379b1dc4277` (Account C): 1 tx(s), total fee 0.000029 PHRS
- `0x363b5fb560def98038d2450815be2216378453d4` (Account A): 3 tx(s), total fee 0.000092 PHRS
- `0x8a0d753a2081efc7bbb8a8b2391d37090d258b34` (Account B): 1 tx(s), total fee 0.000034 PHRS

## Snapshot period summary (block 34256275 -> 34258598)

From `snapshot-20261209T140649Z.json` to `snapshot-20261209T144829Z.json`. Deltas cover ALL activity in the period, not just the listed txs — do not attribute a whole-period delta to a single tx.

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

