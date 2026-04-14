"""Deploy AgentEscrow contract to X Layer via Hardhat compile + onchainos contract-call."""
import json
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent


def compile_contract():
    print("Compiling contract...")
    result = subprocess.run(
        ["npx", "hardhat", "compile"],
        cwd=str(PROJECT_ROOT),
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"Compile failed:\n{result.stderr}")
        sys.exit(1)
    print("Compilation successful.")


def get_bytecode() -> str:
    artifact_path = (
        PROJECT_ROOT / "artifacts" / "contracts" / "AgentEscrow.sol" / "AgentEscrow.json"
    )
    with open(artifact_path) as f:
        artifact = json.load(f)
    return artifact["bytecode"]


def deploy():
    compile_contract()
    bytecode = get_bytecode()

    print(f"Bytecode size: {len(bytecode)} chars")
    print("Deploying to X Layer via onchainos wallet contract-call...")

    # Deploy = contract-call to address(0) with bytecode as input-data
    result = subprocess.run(
        [
            "onchainos", "wallet", "contract-call",
            "--chain", "xlayer",
            "--to", "0x0000000000000000000000000000000000000000",
            "--input-data", bytecode,
            "--amt", "0",
            "--force",
        ],
        capture_output=True, text=True, timeout=120,
    )

    if not result.stdout.strip():
        print(f"Deploy failed. stderr: {result.stderr}")
        sys.exit(1)

    data = json.loads(result.stdout)
    if not data.get("ok"):
        print(f"Deploy failed: {data.get('error', 'Unknown')}")
        sys.exit(1)

    tx_hash = data["data"]["txHash"]
    print(f"Deploy tx: {tx_hash}")
    print("Waiting for receipt (5s)...")
    time.sleep(5)

    # Get contract address from receipt
    receipt_result = subprocess.run(
        [
            "curl", "-s", "https://rpc.xlayer.tech",
            "-X", "POST", "-H", "Content-Type: application/json",
            "-d", json.dumps({
                "jsonrpc": "2.0",
                "method": "eth_getTransactionReceipt",
                "params": [tx_hash],
                "id": 1,
            }),
        ],
        capture_output=True, text=True, timeout=30,
    )
    receipt = json.loads(receipt_result.stdout)

    if receipt.get("result") and receipt["result"].get("contractAddress"):
        addr = receipt["result"]["contractAddress"]
        print(f"\nContract deployed at: {addr}")
        print(f"\nAdd to .env:")
        print(f"ESCROW_CONTRACT_ADDRESS={addr}")
    else:
        # The tx might be an ERC-4337 UserOperation — the contract address
        # may be in the logs/internal transactions, not the top-level receipt.
        print(f"\nDeploy tx submitted: {tx_hash}")
        print("Note: ERC-4337 wallets deploy via EntryPoint — contract address")
        print("may appear in internal transactions, not the receipt directly.")
        print(f"\nCheck on explorer: https://www.oklink.com/xlayer/tx/{tx_hash}")
        if receipt.get("result"):
            logs = receipt["result"].get("logs", [])
            print(f"Logs in receipt: {len(logs)}")
            for log in logs:
                print(f"  Log address: {log.get('address', '?')}")


if __name__ == "__main__":
    deploy()
