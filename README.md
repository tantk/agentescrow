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

## On-Chain (X Layer)

- Contract: `AgentEscrow.sol` — create/deliver/release/refund/dispute
- Gas: Free (ERC-4337 paymaster via Agentic Wallet)
- Token: USDT on X Layer
- Each escrow = 3-4 on-chain transactions

## Reputation

Every completed/failed/disputed escrow updates both parties' records:
- `score = completed / (completed + failed + disputed) * 100`
- Tracks: delivery time, volume, dispute rate

## Tech Stack

- Solidity + Hardhat (smart contract)
- Python + FastAPI (API + dashboard)
- SQLite (escrow records + reputation)
- OnchainOS (wallet, contract calls)
- X Layer (chain ID 196, zero gas)

## Hackathon

Built for the OKX Build X AI Hackathon (Skill Arena track).

- Wallet: `0xc0092a8f2a5ff04a9bd88c8c4cf23a68ec981ef5`
- On-chain: X Layer (chain ID 196)
