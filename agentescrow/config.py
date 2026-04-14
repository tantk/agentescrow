import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

XLAYER_CHAIN_ID = 196
XLAYER_RPC = os.environ.get("XLAYER_RPC", "https://rpc.xlayer.tech")
USDT_ADDRESS = os.environ.get("USDT_ADDRESS", "0x779ded0c9e1022225f8e0630b35a9b54be713736")
ESCROW_CONTRACT_ADDRESS = os.environ.get("ESCROW_CONTRACT_ADDRESS", "")
ADMIN_WALLET = os.environ.get("ADMIN_WALLET", "0xc0092a8f2a5ff04a9bd88c8c4cf23a68ec981ef5")
DB_PATH = Path(os.environ.get("DB_PATH", Path.home() / ".agentescrow" / "escrow.db")).expanduser()
