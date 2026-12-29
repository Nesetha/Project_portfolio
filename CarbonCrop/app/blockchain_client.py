
import json
import urllib.request
import urllib.error
from pathlib import Path

RPC_URL = "http://127.0.0.1:8545"
CONTRACT_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ABI_PATH = (
    PROJECT_ROOT
    / "blockchain"
    / "artifacts"
    / "contracts"
    / "CarbonCrop.sol"
    / "CarbonCrop.json"
)


def rpc_call(method, params=None):
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params if params is not None else [],
        "id": 1,
    }

    request = urllib.request.Request(
        RPC_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"RPC HTTP error {exc.code}: {details}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(
            f"Cannot reach Hardhat at {RPC_URL}. "
            "Check that 'npx hardhat node' is running."
        ) from exc

    if "error" in data:
        raise RuntimeError(f"RPC error: {data['error']}")

    if "result" not in data:
        raise RuntimeError(f"Unexpected RPC response: {data}")

    return data["result"]


def load_abi():
    if not ABI_PATH.exists():
        raise FileNotFoundError(f"Contract artifact not found: {ABI_PATH}")

    with ABI_PATH.open("r", encoding="utf-8") as file:
        artifact = json.load(file)

    return artifact["abi"]


def encode_call(signature, *arguments):
    """Encode a basic contract call using its function signature."""
    from hashlib import sha3_256

    # Python's sha3_256 is NOT Ethereum Keccak-256.
    # Use the selector values verified from the contract ABI instead.
    selectors = {
        "owner()": "8da5cb5b",
        "nextClaimId()": "e6f5d8c9",
    }

    if signature not in selectors:
        raise ValueError(f"Unsupported function: {signature}")

    return "0x" + selectors[signature]


def call_contract(function_selector):
    """Execute a read-only eth_call against the deployed contract."""
    result = rpc_call(
        "eth_call",
        [
            {
                "to": CONTRACT_ADDRESS,
                "data": function_selector,
            },
            "latest",
        ],
    )
    return result


def main():
    print("Checking CarbonCrop contract connection...")

    chain_id = rpc_call("eth_chainId")
    accounts = rpc_call("eth_accounts")
    block_number = rpc_call("eth_blockNumber")

    print("Chain ID:", int(chain_id, 16))
    print("Available test accounts:", len(accounts))
    print("Latest block:", int(block_number, 16))

    abi = load_abi()
    print("Contract ABI loaded:", len(abi), "entries")

    # Verify the contract exists at the configured address.
    code = rpc_call("eth_getCode", [CONTRACT_ADDRESS, "latest"])

    if code == "0x":
        raise RuntimeError(
            "No contract exists at this address on the current node. "
            "Deploy CarbonCrop to this running node again."
        )

    print("Contract bytecode found at:", CONTRACT_ADDRESS)

    # owner() selector: first four bytes of Keccak-256("owner()")
    owner_data = call_contract("0x8da5cb5b")
    owner_address = "0x" + owner_data[-40:]

    print("Contract owner:", owner_address)
    print("CarbonCrop contract read succeeded!")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, FileNotFoundError, KeyError, ValueError) as exc:
        print("ERROR:", exc)
