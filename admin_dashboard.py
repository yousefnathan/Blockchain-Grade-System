"""
Member 4 — Blockchain Analyst
Task: Admin Dashboard Script

Connects to Ganache, scans every block from 0 to latest, and prints:
  • Total number of students with recorded grades
  • Total GradeCoins minted (totalSupply)
  • Total transactions sent to the StudentGrades contract
  • Top 3 most active wallet addresses (by tx count)
"""

import json
import os
import sys
from collections import Counter
from web3 import Web3

# ── Configuration ──────────────────────────────────────────────────────────────
GANACHE_URL              = "http://127.0.0.1:7545"
GRADES_CONTRACT_ADDRESS  = "0xa9A635BE8898a849fc30c4DBc98848112C3753cb"
TOKEN_CONTRACT_ADDRESS   = "0x66716aB6111B49339dB8f6538b7D0cc7A32D7Dbf"
GRADES_ABI_PATH          = os.path.join("abi", "StudentGradesABI.json")
TOKEN_ABI_PATH           = os.path.join("abi", "GradeCoinABI.json")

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
        print(red("ERROR: Cannot connect to Ganache. Make sure it is running on port 7545."))
        sys.exit(1)
    print(green("✓ Connected to Ganache"))
    return web3

def load_contract(web3, address, abi_path):
    with open(abi_path, "r") as f:
        abi = json.load(f)
    return web3.eth.contract(address=web3.to_checksum_address(address), abi=abi)

# ── Dashboard logic ────────────────────────────────────────────────────────────
def run_dashboard(web3, grades_contract, token_contract):
    grades_addr = web3.to_checksum_address(GRADES_CONTRACT_ADDRESS).lower()
    latest      = web3.eth.block_number

    print(yellow(f"\nScanning blocks 0 → {latest}…"))

    tx_count        = 0          # total txs to StudentGrades contract
    sender_counts   = Counter()  # address → number of txs sent to grades contract
    student_set     = set()      # unique student addresses that got a grade

    for block_num in range(latest + 1):
        try:
            block = web3.eth.get_block(block_num, full_transactions=True)
        except Exception:
            continue
        for tx in block.transactions:
            to  = (tx.get("to") or "").lower()
            frm = (tx.get("from") or "").lower()
            if to == grades_addr:
                tx_count += 1
                sender_counts[frm] += 1

    # Unique students: collect from GradeAdded events
    try:
        grade_events = grades_contract.events.GradeAdded.get_logs(fromBlock=0)
        for evt in grade_events:
            student_set.add(evt["args"]["student"].lower())
    except Exception as e:
        print(yellow(f"  (Could not read GradeAdded events: {e})"))

    # Total coins minted: read totalSupply from token contract
    try:
        total_supply_wei = token_contract.functions.totalSupply().call()
        total_supply     = web3.from_wei(total_supply_wei, "ether")
    except Exception as e:
        total_supply = "N/A"
        print(yellow(f"  (Could not read totalSupply: {e})"))

    # Admin address
    try:
        admin_address = grades_contract.functions.owner().call()
    except Exception:
        admin_address = "N/A"

    # Top 3 senders
    top3 = sender_counts.most_common(3)

    # ── Print report ───────────────────────────────────────────────────────────
    width = 60
    sep   = "─" * width

    print()
    print(bold("╔" + "═" * (width - 2) + "╗"))
    print(bold("║{:^{}}║".format("  ADMIN DASHBOARD — Student Grade System  ", width - 2)))
    print(bold("╚" + "═" * (width - 2) + "╝"))
    print()

    print(bold("  System Info"))
    print("  " + sep)
    print(f"  {'Current Admin':<28}: {cyan(admin_address)}")
    print(f"  {'Blocks scanned':<28}: {cyan(str(latest + 1))}")
    print()

    print(bold("  Statistics"))
    print("  " + sep)
    print(f"  {'Students with grades':<28}: {cyan(str(len(student_set)))}")
    print(f"  {'Total GradeCoins minted':<28}: {cyan(str(total_supply) + ' GC')}")
    print(f"  {'Total txs on grades contract':<28}: {cyan(str(tx_count))}")
    print()

    print(bold("  Top 3 Most Active Addresses"))
    print("  " + sep)
    if top3:
        for rank, (addr, count) in enumerate(top3, 1):
            print(f"  #{rank}  {cyan(addr)}  ({count} tx)")
    else:
        print("  No transactions found yet.")
    print()

# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    web3             = connect()
    grades_contract  = load_contract(web3, GRADES_CONTRACT_ADDRESS, GRADES_ABI_PATH)
    token_contract   = load_contract(web3, TOKEN_CONTRACT_ADDRESS,  TOKEN_ABI_PATH)
    run_dashboard(web3, grades_contract, token_contract)
