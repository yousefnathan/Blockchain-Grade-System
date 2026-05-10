from web3 import Web3

def to_wei(amount, unit='ether'):
    """
    Converts a human-readable amount (e.g., 50 GC) to Wei.
    Standard ERC20 tokens use 18 decimals.
    """
    return Web3.to_wei(amount, unit)

def from_wei(amount_wei, unit='ether'):
    """
    Converts Wei back to a human-readable format (e.g., for printing balances).
    """
    return Web3.from_wei(amount_wei, unit)

def format_address(address):
    """
    Ensures the Ethereum address is in the correct Checksum format.
    """
    return Web3.to_checksum_address(address)