"""
Member 4 — Blockchain Analyst
Task: Balance Snapshot Exporter

Scans every block on the Ganache chain to collect all addresses that
have ever sent or received a transaction. For each unique address it reads:
  • GradeCoin balance  (from the ERC-20 contract)
  • ETH balance        (from web3.eth.get_balance)

Saves the snapshot to a CSV file:
  Account Address, Grade Coin Balance, ETH Balance
"""

import csv
import json
import os
import sys
from datetime import datetime
from web3 import Web3

# ── Configuration ──────────────────────────────────────────────────────────────
GANACHE_URL             = "http://127.0.0.1:7545"
TOKEN_CONTRACT_ADDRESS  = "0x66716aB6111B49339dB8f6538b7D0cc7A32D7Dbf"
TOKEN_ABI_PATH          = os.path.join("abi", "GradeCoinABI.json")
OUTPUT_CSV              = "balance_snapshot.csv"   # written next to this script

# ── Colour helpers ─────────────────────────────────────────────────────────────
def cyan(s):   return f"\033[96m{s}\033[0m"
def green(s):  return f"\033[92m{s}\033[0m"
def yellow(s): return f"\033[93m{s}\033[0m"
def bold(s):   return f"\033[1m{s}\033[0m"
def red(s):    return f"\033[91m{s}\033[0m"

# ── Setup ──────────────────────────────────────────────────────────────────────
def connect():
    web3 = Web3(Web3.HTTPProvider(GANACHE_URL))
    if not web3.is_connected():
        print(red("ERROR: Cannot connect to Ganache."))
        sys.exit(1)
    print(green("✓ Connected to Ganache"))
    return web3

def load_contract(web3, address, abi_path):
    with open(abi_path, "r") as f:
        abi = json.load(f)
    return web3.eth.contract(address=web3.to_checksum_address(address), abi=abi)

# ── Snapshot logic ─────────────────────────────────────────────────────────────
def collect_addresses(web3):
    """
    Scan every block and collect every address that has ever appeared as
    tx sender or receiver. Also include all current Ganache accounts so
    the snapshot is complete even for accounts with no transactions yet.
    """
    address_set = set()

    # Always include all current Ganache accounts
    for acc in web3.eth.accounts:
        address_set.add(web3.to_checksum_address(acc))

    latest = web3.eth.block_number
    print(yellow(f"  Scanning {latest + 1} block(s) for addresses…"))

    for block_num in range(latest + 1):
        try:
            block = web3.eth.get_block(block_num, full_transactions=True)
        except Exception:
            continue
        for tx in block.transactions:
            frm = tx.get("from")
            to  = tx.get("to")
            if frm:
                address_set.add(web3.to_checksum_address(frm))
            if to:
                address_set.add(web3.to_checksum_address(to))

    return sorted(address_set)

def export_snapshot(web3, token_contract, addresses):
    """Read balances for every address and write the CSV."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows      = []

    print(yellow(f"  Reading balances for {len(addresses)} address(es)…"))

    for addr in addresses:
        try:
            gc_wei  = token_contract.functions.balanceOf(addr).call()
            gc_bal  = float(web3.from_wei(gc_wei, "ether"))
        except Exception:
            gc_bal = 0.0

        try:
            eth_wei = web3.eth.get_balance(addr)
            eth_bal = float(web3.from_wei(eth_wei, "ether"))
        except Exception:
            eth_bal = 0.0

        rows.append((addr, gc_bal, eth_bal))

    # Write CSV
    output_path = OUTPUT_CSV
    with open(output_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["Account Address", "Grade Coin Balance", "ETH Balance"])
        for addr, gc, eth in rows:
            writer.writerow([addr, f"{gc:.6f}", f"{eth:.6f}"])

    return output_path, rows, timestamp

def print_preview(rows, timestamp):
    """Print the first 10 rows of the snapshot to the terminal."""
    preview = rows[:10]

    col_addr = 44
    col_gc   = 18
    col_eth  = 14
    sep      = f"+{'-'*(col_addr+2)}+{'-'*(col_gc+2)}+{'-'*(col_eth+2)}+"

    print()
    print(bold("  BALANCE SNAPSHOT"))
    print(f"  Generated at: {cyan(timestamp)}")
    print()
    print(sep)
    print(f"| {'Account Address':<{col_addr}} | {'Grade Coin Balance':>{col_gc}} | {'ETH Balance':>{col_eth}} |")
    print(sep)

    for addr, gc, eth in preview:
        print(f"| {addr:<{col_addr}} | {gc:>{col_gc}.6f} | {eth:>{col_eth}.6f} |")

    print(sep)
    if len(rows) > 10:
        print(f"  … and {len(rows) - 10} more row(s) in the CSV file.")
    print()

# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(bold("\n  Balance Snapshot Exporter"))
    print("  " + "─" * 50)

    web3           = connect()
    token_contract = load_contract(web3, TOKEN_CONTRACT_ADDRESS, TOKEN_ABI_PATH)

    addresses            = collect_addresses(web3)
    output_path, rows, ts = export_snapshot(web3, token_contract, addresses)

    print_preview(rows, ts)
    print(green(f"  ✓ Snapshot saved → {output_path}"))
    print(f"  Total accounts : {cyan(str(len(rows)))}")
    print()
