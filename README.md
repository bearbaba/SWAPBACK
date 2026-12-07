# SWAPBACK — Consensus Exchange Eligibility with Scarce Replacement Inventory Holds

A GenLayer Intelligent Contract that judges product-exchange disputes with validator consensus and binds every ELIGIBLE verdict to exactly one scarce replacement unit on-chain. Verdicts move real state: reserve → fulfill / expire / cancel, with inventory conservation asserted on every write.

## Live on Studionet (07/12/2026)

- **Contract:** `SwapbackExchange` — [`0x36785a1cE308DAba8416d59baC5E8BF9C336e427`](https://explorer-studio.genlayer.com/address/0x36785a1cE308DAba8416d59baC5E8BF9C336e427) (protocol `swapback-exchange-v1`, 11 methods)
- **Deploy tx:** `0x991077faf16762b006626697dda6b69a0829cc9018668f6180d59351babb15d7`
- **Demo:** 4 claims — ELIGIBLE → reserve → fulfill; DENIED (preference only); wrong-role reserve rejected; hold expiry releases stock and re-reserve succeeds. Six abuse attempts (wrong digest, double-reserve, replay fulfill, denied reserve, wrong role, expired fulfill) finalized with execution ERROR. Full tx table in [SUBMISSION.md](SUBMISSION.md), raw transcript in [tests/studionet-demo-transcript.txt](tests/studionet-demo-transcript.txt).
- **Final state (read back):** inventory `{seeded: 2, available: 1, held: 0, fulfilled: 1, conserved: true}`, stats `{claims_filed: 4, holds_expired: 1, units_fulfilled: 1}`.
- **Video:** `video/swapback-demo.mp4` (114s, real explorer footage, burned subtitles).
- **Tests:** 37/37 (`python3 -m unittest discover -s tests -v`), `genvm-lint check` clean. Security mapping in [SECURITY.md](SECURITY.md).

**Honest scope:** Studionet/testnet demonstration, not audited. The demo signs with one wallet (operator + buyer; the seller of record never signs and the operator fulfills as warehouse agent — seller-signed fulfillment is covered by unit tests). Briefs are public summaries anchored by a SHA-256 snapshot hash; the contract does not fetch source evidence itself. No real shipment moves: the on-chain effect is the replacement-hold state a downstream warehouse pins to.

## Why this needs GenLayer

"Did the delivered item materially differ from what was advertised?" is a subjective judgment over natural-language evidence — exactly what validator LLM consensus is for. But the consequence is scarce-stock accounting, which must stay deterministic. SWAPBACK splits the two: validators re-derive the verdict and must ground it in a verbatim quote from the brief and a verbatim clause from the rubric; deterministic code then moves exactly one inventory unit, pins the hold to the decision digest, and asserts `available + held + fulfilled = seeded` on every write.

## How it works

1. `seed_inventory(sku, quantity)` — operator stocks replacement units on-chain.
2. `file_claim(claim_id, buyer, seller, sku, snapshot_sha256, brief, rubric)` — buyer (or operator on their behalf) seals the advertised-vs-delivered evidence.
3. `adjudicate(claim_id)` — validators independently judge material conflict; disagreement records no verdict. Outcomes: `ELIGIBLE` / `DENIED`, with a decision digest.
4. `reserve(claim_id, decision_digest, hold_seconds)` — buyer holds exactly one unit until the deadline; wrong digest, double-reserve, denied claims and out-of-stock all revert.
5. `fulfill(claim_id)` — seller or operator warehouse fulfills once; replay and post-expiry fulfillment revert.
6. `expire_hold(claim_id)` / `cancel(claim_id)` — release the unit back to available; expiry is permissionless and the claim can reserve again.

| Method | Kind | Purpose |
|---|---|---|
| `seed_inventory` | write | Operator stocks/restocks a SKU |
| `file_claim` | write | Seal a claim with evidence brief + rubric |
| `adjudicate` | write | Validator consensus verdict (ELIGIBLE/DENIED) |
| `reserve` | write | Hold one unit, pinned to decision digest |
| `fulfill` | write | Consume the hold exactly once |
| `cancel` | write | Cancel claim, releasing any hold |
| `expire_hold` | write | Release an expired hold (anyone) |
| `get_inventory` | view | SKU buckets + conservation flag |
| `get_claim` | view | Claim state, verdict, digest, deadline |
| `get_stats` | view | Protocol counters |
| `get_protocol_version` | view | `swapback-exchange-v1` |

## Run the tests / demo

```bash
python3 -m unittest discover -s tests -v
genvm-lint check contracts/SwapbackExchange.py
python3 scripts/deploy_and_demo.py   # Studionet; reads key from ~/.local/share/open-math/muse-agent.key
```

The earlier `contracts/ExchangeCourt.py` draft (verdict-only, no inventory) is superseded by `SwapbackExchange`; it remains in history for reference. The local SQLite exchange pilot below is the off-chain presentation layer.

---

## Local exchange pilot (off-chain presentation layer)

Runnable **local SQLite exchange pilot**: buyer claim → store reply → purchase-time evidence freeze → manual fixture decision → buyer-selected compatible SKU → atomic hold → matching return → one replacement order → readback.

Node.js 24+, no third-party runtime packages:

```bash
npm run demo
npm test
```

Open http://127.0.0.1:4200. Loopback only. Persistent demo DB: `data/swapback.sqlite`. Demo role and buyer headers are *not authentication*; non-demo mode fails closed.

Read [acceptance and remaining gaps](docs/ACCEPTANCE.md).
