# SparkGaslessDemo — allowlist demo app (added 2026-12-16)

A minimal, rate-limited demo app deployed so **TargetedSponsor**
(`0x78e4F60a08118F57b63f063bAC296cC38a4adA66`) can sponsor a real user
action on Pharos Atlantic Testnet, complementing this repo's Track 2
preflight guard (`guard.py`), which predicts sponsor decisions before
signing.

> Note on timing: the Track 2 submission form was submitted on
> 2026-12-14 against commit
> `f2d43caa89dea8b403a1993cf3435d503190e048`. This `demo/` folder was
> added afterwards (2026-12-16) for the TargetedSponsor allowlist
> request; it does not change the submitted Track 2 deliverable or its
> evidence.

## Deployment (Atlantic Testnet, chain 688689)

| Field | Value |
| --- | --- |
| Contract | `SparkGaslessDemo` |
| Address | `0x2E56BA79679f7876822BB93c0CDD46dE83bbb23A` |
| Explorer | https://atlantic.pharosscan.xyz/address/0x2e56ba79679f7876822bb93c0cdd46de83bbb23a |
| Deploy tx | `0x547c491bcc0dda0687312491f6ff0b4937b1a0f69c6d2107e2a54d8395971f0c` (block 34777004) |
| Deployer / owner | Account A `0x363B5FB560def98038d2450815be2216378453d4` |
| Compiler | solc `0.8.26+commit.8a97fa7a`, optimizer 200 runs, EVM `paris` |
| First `checkIn()` proof | tx `0x6552c2478aaae2705ee537945851d45a5654e86e572c64ed02b570fb0d8368a3` (block 34777037, self-paid from Account C, status 1) |

Machine-readable record: `deployment.json`, `checkin-proof.json`,
`artifact.json` (ABI + bytecode), `standard-input.json` (solc standard
JSON input used for compilation and source verification).

## What the contract does

`checkIn()` records one check-in for `msg.sender` and emits
`CheckedIn(user, userCheckIns, totalCheckIns)`. That is the whole app —
deliberately boring, because TargetedSponsor sponsors **every** sender
that calls an allowlisted contract, so the app itself must carry the
limits:

- **Per-sender cooldown:** 1 check-in per address per hour
  (`COOLDOWN = 1 hours`), reverting with `CooldownActive(retryAt)`.
- **Global daily cap:** `MAX_CHECKINS_PER_DAY = 1000`, reverting with
  `DailyCapReached(day)` — bounds total sponsored volume per day.
- **Owner pause:** `setPaused(bool)`, owner only.
- **No value, no external calls, no loops, no token logic.** Nothing to
  drain, nothing that burns unbounded gas.
- **Read-only preview:** `canCheckIn(user)` returns the same decision
  `checkIn()` would make, so a client (or this repo's guard) can avoid
  broadcasting a sponsored call that would revert and still burn quota.

## Reproduce

```sh
# compile (solc-js 0.8.26, optimizer 200, evmVersion paris)
# input: standard-input.json -> artifact.json

# deploy (self-paid, Account A; keys from env file, never committed)
.venv-step2/bin/python demo/deploy.py
```
