"""
Auto-Setup Script — Permanent Report Card
==========================================
This script seeds the blockchain with fake student data so the app
is ready to test immediately after deployment.

What it does:
  1. Connects to Ganache
  2. Loads both contracts (StudentGrades + GradeCoin)
  3. Registers 3 fake students (accounts 1, 2, 3)
  4. Adds grades for each student in multiple subjects
  5. Mints GradeCoin rewards based on each grade
"""

import json
import os
import sys
from web3 import Web3

# ── Colour helpers ─────────────────────────────────────────────────────────────
def green(s):  return f"\033[92m{s}\033[0m"
def red(s):    return f"\033[91m{s}\033[0m"
def yellow(s): return f"\033[93m{s}\033[0m"
def cyan(s):   return f"\033[96m{s}\033[0m"
def bold(s):   return f"\033[1m{s}\033[0m"

# ── Config ─────────────────────────────────────────────────────────────────────
GANACHE_URL             = "http://127.0.0.1:7545"
GRADES_CONTRACT_ADDRESS = "0xa9A635BE8898a849fc30c4DBc98848112C3753cb"
TOKEN_CONTRACT_ADDRESS  = "0x66716aB6111B49339dB8f6538b7D0cc7A32D7Dbf"
GRADES_ABI_PATH         = os.path.join("abi", "StudentGradesABI.json")
TOKEN_ABI_PATH          = os.path.join("abi", "GradeCoinABI.json")
GAS_LIMIT               = 200000

# ── Reward logic (same as reward_system.py) ────────────────────────────────────
def calculate_reward(grade):
    if grade >= 90: return 100
    elif grade >= 80: return 50
    elif grade >= 70: return 20
    return 5

# ── Fake student data ──────────────────────────────────────────────────────────
# Format: (name, [(subject, grade), ...])
# accounts[1], accounts[2], accounts[3] will be used
FAKE_STUDENTS = [
    ("Ahmed",  [("Math", 95), ("Physics", 88), ("English", 76)]),
    ("Marina", [("Math", 72), ("Chemistry", 91), ("English", 85)]),
    ("Ali",    [("Math", 60), ("Physics", 55), ("English", 70)]),
]

# ── Setup ──────────────────────────────────────────────────────────────────────
def connect():
    web3 = Web3(Web3.HTTPProvider(GANACHE_URL))
    if not web3.is_connected():
        print(red("ERROR: Cannot connect to Ganache. Make sure it is running on port 7545."))
        sys.exit(1)
    print(green("✓ Connected to Ganache"))
    return web3

def load_contract(web3, address, abi_path):
    try:
        with open(abi_path, "r") as f:
            abi = json.load(f)
    except FileNotFoundError:
        print(red(f"ERROR: ABI file not found → {abi_path}"))
        sys.exit(1)
    return web3.eth.contract(address=web3.to_checksum_address(address), abi=abi)

# ── Main setup logic ───────────────────────────────────────────────────────────
def run_setup(web3, grades_contract, token_contract):
    admin    = web3.eth.accounts[0]
    accounts = web3.eth.accounts

    print()
    print(bold("── Step 1: Register Students ────────────────────────"))

    for i, (name, subjects_grades) in enumerate(FAKE_STUDENTS):
        student_addr = accounts[i + 1]   # accounts[1], [2], [3]

        # Check if already registered
        try:
            already = grades_contract.functions.isRegistered(student_addr).call()
        except Exception as e:
            print(red(f"  ERROR checking registration for {name} → {e}"))
            continue

        if already:
            print(yellow(f"  ⚠ {name} ({student_addr[:12]}…) already registered — skipping"))
        else:
            try:
                tx = grades_contract.functions.registerUser(name).transact({
                    "from": student_addr,
                    "gas": GAS_LIMIT
                })
                web3.eth.wait_for_transaction_receipt(tx)
                print(green(f"  ✓ Registered: {name} ({student_addr[:12]}…)"))
            except Exception as e:
                print(red(f"  ERROR registering {name} → {e}"))
                continue

    print()
    print(bold("── Step 2: Add Grades + Mint Rewards ───────────────"))

    for i, (name, subjects_grades) in enumerate(FAKE_STUDENTS):
        student_addr = accounts[i + 1]
        print()
        print(cyan(f"  Student: {name} ({student_addr[:12]}…)"))

        for subject, grade in subjects_grades:
            # Add grade
            try:
                tx = grades_contract.functions.addGrade(
                    student_addr, subject, grade
                ).transact({
                    "from": admin,
                    "gas": GAS_LIMIT
                })
                web3.eth.wait_for_transaction_receipt(tx)
                print(green(f"    ✓ Added grade: {subject} = {grade}"))
            except Exception as e:
                print(red(f"    ERROR adding grade {subject} → {e}"))
                continue

            # Mint reward
            try:
                reward      = calculate_reward(grade)
                reward_wei  = web3.to_wei(reward, "ether")
                tx2 = token_contract.functions.mint(student_addr, reward_wei).transact({
                    "from": admin,
                    "gas": GAS_LIMIT
                })
                web3.eth.wait_for_transaction_receipt(tx2)
                print(green(f"    ✓ Minted reward: {reward} GC (grade {grade})"))
            except Exception as e:
                print(red(f"    ERROR minting reward → {e}"))

    print()
    print(bold("── Step 3: Summary ──────────────────────────────────"))

    for i, (name, _) in enumerate(FAKE_STUDENTS):
        student_addr = accounts[i + 1]
        try:
            gc_wei  = token_contract.functions.balanceOf(student_addr).call()
            gc_bal  = web3.from_wei(gc_wei, "ether")
            _, subjs, grades = grades_contract.functions.getGrades(student_addr).call()
            print(f"  {name:<10} | Subjects: {len(subjs)} | GradeCoin Balance: {cyan(str(gc_bal) + ' GC')}")
        except Exception as e:
            print(red(f"  ERROR reading summary for {name} → {e}"))

    print()
    print(green("✓ Setup completed successfully! The app is ready to test."))
    print()

# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(bold("\n╔═══════════════════════════════════════╗"))
    print(bold("║        Auto-Setup Script              ║"))
    print(bold("║     Permanent Report Card             ║"))
    print(bold("╚═══════════════════════════════════════╝\n"))

    web3            = connect()
    grades_contract = load_contract(web3, GRADES_CONTRACT_ADDRESS, GRADES_ABI_PATH)
    token_contract  = load_contract(web3, TOKEN_CONTRACT_ADDRESS,  TOKEN_ABI_PATH)

    run_setup(web3, grades_contract, token_contract)
