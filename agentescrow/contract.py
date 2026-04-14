"""Contract interaction wrapper — web3.py for reads, onchainos CLI for writes."""

import json
import subprocess
from pathlib import Path

from web3 import Web3

from agentescrow.config import XLAYER_RPC, ESCROW_CONTRACT_ADDRESS


def get_web3() -> Web3:
    return Web3(Web3.HTTPProvider(XLAYER_RPC))


def get_contract_abi() -> list:
    artifact_path = (
        Path(__file__).parent.parent
        / "artifacts"
        / "contracts"
        / "AgentEscrow.sol"
        / "AgentEscrow.json"
    )
    with open(artifact_path) as f:
        return json.load(f)["abi"]


def get_contract(w3: Web3 | None = None, address: str | None = None):
    if w3 is None:
        w3 = get_web3()
    addr = address or ESCROW_CONTRACT_ADDRESS
    return w3.eth.contract(
        address=Web3.to_checksum_address(addr),
        abi=get_contract_abi(),
    )


def read_escrow(escrow_id: int, address: str | None = None) -> dict:
    contract = get_contract(address=address)
    result = contract.functions.getEscrow(escrow_id).call()
    states = ["Created", "Delivered", "Released", "Refunded", "Disputed"]
    return {
        "buyer": result[0],
        "seller": result[1],
        "token": result[2],
        "amount": result[3],
        "deadline": result[4],
        "proofHash": "0x" + result[5].hex(),
        "state": states[result[6]],
    }


def read_next_escrow_id(address: str | None = None) -> int:
    contract = get_contract(address=address)
    return contract.functions.nextEscrowId().call()


def run_onchainos(*args: str, timeout: int = 60) -> dict:
    result = subprocess.run(
        ["onchainos", *args],
        capture_output=True, text=True, timeout=timeout,
    )
    if not result.stdout.strip():
        raise RuntimeError(f"onchainos returned no output. stderr: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    if not data.get("ok"):
        raise RuntimeError(data.get("error", "Unknown error"))
    return data


def call_contract(calldata: str, contract_address: str | None = None) -> str:
    """Call the escrow contract via onchainos wallet contract-call. Returns tx hash."""
    addr = contract_address or ESCROW_CONTRACT_ADDRESS
    result = run_onchainos(
        "wallet", "contract-call",
        "--chain", "xlayer",
        "--to", addr,
        "--input-data", calldata,
        "--amt", "0",
        "--force",
    )
    return result["data"]["txHash"]


def encode_create_escrow(seller: str, token: str, amount: int, timeout: int) -> str:
    contract = get_contract()
    return contract.functions.createEscrow(
        Web3.to_checksum_address(seller),
        Web3.to_checksum_address(token),
        amount,
        timeout,
    )._encode_transaction_data()


def encode_deliver(escrow_id: int, proof_hash: bytes) -> str:
    contract = get_contract()
    return contract.functions.deliver(escrow_id, proof_hash)._encode_transaction_data()


def encode_release(escrow_id: int) -> str:
    contract = get_contract()
    return contract.functions.release(escrow_id)._encode_transaction_data()


def encode_refund(escrow_id: int) -> str:
    contract = get_contract()
    return contract.functions.refund(escrow_id)._encode_transaction_data()


def encode_dispute(escrow_id: int) -> str:
    contract = get_contract()
    return contract.functions.dispute(escrow_id)._encode_transaction_data()
