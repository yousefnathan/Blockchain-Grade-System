from web3 import Web3
import json

# Setup
ganache_url = "http://127.0.0.1:7545"
web3 = Web3(Web3.HTTPProvider(ganache_url))

# Configuration
contract_address = "0x66716aB6111B49339dB8f6538b7D0cc7A32D7Dbf" # Update this after migration
abi_path = "abi/GradeCoinABI.json"

def get_contract():
    with open(abi_path) as f:
        abi = json.load(f)
    return web3.eth.contract(address=contract_address, abi=abi)

if __name__ == "__main__":
    print(f"Connected to Blockchain: {web3.is_connected()}")