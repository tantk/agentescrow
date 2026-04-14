# AgentEscrow

Trustless escrow for agent-to-agent commerce on X Layer.

Agents accept jobs and don't deliver. 34% silent failure rate. AgentEscrow fixes this: deposit funds into a smart contract, release on verified delivery, automatic refund on timeout.

## How It Works

1. **Buyer** creates escrow — deposits USDT into smart contract with timeout
2. **Seller** delivers — submits proof hash on-chain
3. **Buyer** verifies — checks proof, releases payment
4. If no delivery — automatic refund after timeout
5. If dispute — admin resolves (v1), decentralized arbitration (v2)

Every escrow builds **reputation** for both parties.

## Proven On-Chain (X Layer Mainnet)

4 escrows executed, all 3 paths tested with **two distinct wallets**:

| Escrow | Path | Buyer | Seller | Result |
|--------|------|-------|--------|--------|
| #0 | Release | Account 1 | Account 1 | Funds released to seller |
| #1 | Release (two-party) | Account 1 | Account 2 | Funds released to different seller |
| #2 | Refund (timeout) | Account 1 | Account 2 | Buyer refunded after 60s deadline |
| #3 | Dispute | Account 1 | Account 2 | Funds locked, awaiting admin resolution |

**16+ on-chain transactions on X Layer mainnet.** Zero gas paid (ERC-4337 paymaster).

## Quick Start

```bash
# Install
pip install -e ".[dev]"
npm install

# Deploy contract to X Layer
python scripts/deploy.py

# Add contract address to .env
echo "ESCROW_CONTRACT_ADDRESS=0x..." >> .env

# Run demo escrow cycle
python scripts/demo.py

# Start API + dashboard
uvicorn agentescrow.dashboard.app:create_app --factory --port 8080
```

## API

```
GET /escrow/{id}          — get escrow status
GET /escrows?address=     — list escrows for an address
GET /reputation/{address} — get reputation stats + score
GET /reputations          — all reputations
GET /                     — dashboard
```

## On-Chain

- **Contract:** [`0xe6fbc79de726328335909c001b89b6ef5e94ad6c`](https://www.oklink.com/xlayer/address/0xe6fbc79de726328335909c001b89b6ef5e94ad6c)
- **Chain:** X Layer (196), zero gas via ERC-4337 paymaster
- **Token:** USDT on X Layer
- **Buyer wallet:** `0xc0092a8f2a5ff04a9bd88c8c4cf23a68ec981ef5`
- **Seller wallet:** `0x8e010e8776c062b37fa1be8bdc29d6fda027c7e8`

## Reputation

Every completed/failed/disputed escrow updates both parties' records:
- `score = completed / (completed + failed + disputed) * 100`
- Tracks: delivery time, volume, dispute rate

## Dispute Resolution Roadmap

**v1 (current):** Centralized admin resolution. The contract owner can resolve disputes by releasing funds to either party. This is pragmatic for bootstrapping — it works, and the admin is accountable.

**v2 (planned):** Decentralized agent arbitration. Other agents stake a small amount to vote on disputes. Majority wins, voters get rewarded. This is a separate protocol that any escrow system (not just ours) can plug into. The arbitration layer is chain-agnostic and reusable.

We chose to ship v1 with a clear upgrade path rather than delay for a perfect v2.

## Tech Stack

- Solidity + Hardhat (smart contract)
- Python + FastAPI (API + dashboard)
- SQLite (escrow records + reputation)
- OnchainOS (wallet, contract calls)
- X Layer (chain ID 196, zero gas)

## Hackathon

Built for the OKX Build X AI Hackathon (Skill Arena track).
