import json
import os
import sys
from web3 import Web3

# ── Import reward logic from utils.py ──────────────────────────────────────────
try:
    from utils import calculate_reward, get_reward_in_wei
except ImportError:
    def calculate_reward(grade):
        if grade >= 90: return 100
        elif grade >= 80: return 50
        elif grade >= 70: return 20
        return 5
    def get_reward_in_wei(web3_instance, grade):
        return web3_instance.to_wei(calculate_reward(grade), 'ether')

# ── Colour helpers (works on most terminals) ───────────────────────────────────
def red(msg):    return f"\033[91m{msg}\033[0m"
def green(msg):  return f"\033[92m{msg}\033[0m"
def yellow(msg): return f"\033[93m{msg}\033[0m"
def cyan(msg):   return f"\033[96m{msg}\033[0m"
def bold(msg):   return f"\033[1m{msg}\033[0m"

# ── Config ─────────────────────────────────────────────────────────────────────
GANACHE_URL              = "http://127.0.0.1:7545"
GRADES_CONTRACT_ADDRESS  = "0xa9A635BE8898a849fc30c4DBc98848112C3753cb"
TOKEN_CONTRACT_ADDRESS   = "0x66716aB6111B49339dB8f6538b7D0cc7A32D7Dbf"
GRADES_ABI_PATH          = os.path.join("abi", "StudentGradesABI.json")
TOKEN_ABI_PATH           = os.path.join("abi", "GradeCoinABI.json")
ADMIN_PASSWORD           = "admin123"
GAS_LIMIT                = 200000

# ── Globals filled during startup ─────────────────────────────────────────────
web3           = None
grades_contract = None
token_contract  = None
user_address    = None
user_name       = "User"

# ══════════════════════════════════════════════════════════════════════════════
# SETUP
# ══════════════════════════════════════════════════════════════════════════════

def load_abi(path):
    with open(path, "r") as f:
        return json.load(f)

def connect():
    global web3, grades_contract, token_contract

    web3 = Web3(Web3.HTTPProvider(GANACHE_URL))
    if not web3.is_connected():
        print(red("ERROR: Cannot connect to Ganache. Make sure it is running on port 7545."))
        sys.exit(1)
    print(green("✓ Connected to Ganache"))

    try:
        grades_abi = load_abi(GRADES_ABI_PATH)
    except FileNotFoundError:
        print(red(f"ERROR: ABI file not found → {GRADES_ABI_PATH}"))
        sys.exit(1)

    try:
        token_abi = load_abi(TOKEN_ABI_PATH)
    except FileNotFoundError:
        print(red(f"ERROR: ABI file not found → {TOKEN_ABI_PATH}"))
        sys.exit(1)

    grades_contract = web3.eth.contract(
        address=web3.to_checksum_address(GRADES_CONTRACT_ADDRESS),
        abi=grades_abi
    )
    token_contract = web3.eth.contract(
        address=web3.to_checksum_address(TOKEN_CONTRACT_ADDRESS),
        abi=token_abi
    )
    print(green("✓ Contracts loaded"))

def choose_account():
    global user_address
    print()
    accounts = web3.eth.accounts
    print(bold("── Ganache Accounts ─────────────────────────────────"))
    for i, acc in enumerate(accounts):
        print(f"  [{i}] {acc}")
    print("─────────────────────────────────────────────────────")
    while True:
        try:
            idx = int(input("Enter your account index (0-9): ").strip())
            if 0 <= idx < len(accounts):
                user_address = accounts[idx]
                print(green(f"✓ Using account: {user_address}"))
                return
            else:
                print(red("ERROR: Index out of range."))
        except ValueError:
            print(red("ERROR: Please enter a number."))

def registration_check():
    global user_name
    try:
        registered = grades_contract.functions.isRegistered(user_address).call()
    except Exception as e:
        print(red(f"ERROR: Could not check registration → {e}"))
        sys.exit(1)

    if not registered:
        print()
        print(yellow("You are not registered yet."))
        while True:
            name = input("Enter your name: ").strip()
            if name:
                break
            print(red("ERROR: Name cannot be empty."))
        try:
            tx_hash = grades_contract.functions.registerUser(name).transact(
                {"from": user_address, "gas": GAS_LIMIT}
            )
            web3.eth.wait_for_transaction_receipt(tx_hash)
            user_name = name
            print(green(f"✓ Registered successfully as '{name}'"))
        except Exception as e:
            print(red(f"ERROR: Registration failed → {e}"))
            sys.exit(1)
    else:
        try:
            name, _, _ = grades_contract.functions.getGrades(user_address).call()
            user_name = name if name else "Student"
        except Exception:
            user_name = "Student"

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE 1 — VIEW GRADES
# ══════════════════════════════════════════════════════════════════════════════

def view_my_grades():
    print()
    try:
        name, subjects, grade_values = grades_contract.functions.getGrades(user_address).call()
    except Exception as e:
        print(red(f"ERROR: Could not fetch grades → {e}"))
        return

    if not subjects:
        print(yellow("No grades recorded yet."))
        return

    col1 = max(len("Subject"), max(len(s) for s in subjects)) + 2
    col2 = max(len("Grade"), 7)
    sep  = f"+{'-'*(col1+2)}+{'-'*(col2+2)}+"

    print(sep)
    print(f"| {'Subject':<{col1}} | {'Grade':^{col2}} |")
    print(sep)
    for subject, grade in zip(subjects, grade_values):
        print(f"| {subject:<{col1}} | {grade:^{col2}} |")
    print(sep)

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE 2 — CHECK BALANCE
# ══════════════════════════════════════════════════════════════════════════════

def check_balance():
    print()
    try:
        coin_wei  = token_contract.functions.balanceOf(user_address).call()
        coin_bal  = web3.from_wei(coin_wei, "ether")
    except Exception as e:
        print(red(f"ERROR: Could not fetch GradeCoin balance → {e}"))
        return

    try:
        eth_wei  = web3.eth.get_balance(user_address)
        eth_bal  = web3.from_wei(eth_wei, "ether")
    except Exception as e:
        print(red(f"ERROR: Could not fetch ETH balance → {e}"))
        return

    print(bold("── Balances ─────────────────────────────────────────"))
    print(f"  GradeCoin Balance : {cyan(str(coin_bal) + ' GC')}")
    print(f"  ETH Balance       : {cyan(str(round(float(eth_bal), 4)) + ' ETH')}")
    print("─────────────────────────────────────────────────────")

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE 3 — ACTIVITY HISTORY
# ══════════════════════════════════════════════════════════════════════════════

def categorise_action(tx, grades_addr, token_addr):
    to = (tx.get("to") or "").lower()
    if to == grades_addr.lower():
        return "Grade / Register"
    if to == token_addr.lower():
        return "Token Transfer"
    return "ETH Transfer"

def view_activity_history():
    print()
    print(yellow("Scanning blockchain… (this may take a moment)"))

    try:
        latest = web3.eth.block_number
    except Exception as e:
        print(red(f"ERROR: Cannot read block number → {e}"))
        return

    rows = []
    for i in range(latest + 1):
        try:
            block = web3.eth.get_block(i, full_transactions=True)
            for tx in block.transactions:
                frm = tx.get("from", "") or ""
                to  = tx.get("to",   "") or ""
                if frm.lower() == user_address.lower() or to.lower() == user_address.lower():
                    action = categorise_action(tx, GRADES_CONTRACT_ADDRESS, TOKEN_CONTRACT_ADDRESS)
                    value  = web3.from_wei(tx.get("value", 0), "ether")
                    rows.append((i, action, value))
        except Exception:
            continue

    if not rows:
        print(yellow("No transactions found for this address."))
        return

    c1, c2, c3 = 7, 20, 10
    sep = f"+{'-'*(c1+2)}+{'-'*(c2+2)}+{'-'*(c3+2)}+"
    print(sep)
    print(f"| {'Block':^{c1}} | {'Action':<{c2}} | {'Value (ETH)':>{c3}} |")
    print(sep)
    for block_num, action, value in rows:
        print(f"| {block_num:^{c1}} | {action:<{c2}} | {str(value):>{c3}} |")
    print(sep)

# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — ADD GRADE
# ══════════════════════════════════════════════════════════════════════════════

def admin_add_grade():
    print()
    admin_acc = web3.eth.accounts[0]

    student_input = input("Student wallet address: ").strip()
    try:
        student_addr = web3.to_checksum_address(student_input)
    except Exception:
        print(red("ERROR: Invalid address."))
        return

    subject = input("Subject name: ").strip()
    if not subject:
        print(red("ERROR: Subject cannot be empty."))
        return

    try:
        grade = int(input("Grade (0-100): ").strip())
        if not (0 <= grade <= 100):
            raise ValueError
    except ValueError:
        print(red("ERROR: Grade must be a number between 0 and 100."))
        return

    # Add grade
    try:
        tx_hash = grades_contract.functions.addGrade(student_addr, subject, grade).transact(
            {"from": admin_acc, "gas": GAS_LIMIT}
        )
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
        print(green(f"✓ Grade added! Tx: {receipt.transactionHash.hex()}"))
    except Exception as e:
        print(red(f"ERROR: addGrade failed → {e}"))
        return

    # Auto-mint reward
    try:
        reward_wei = get_reward_in_wei(web3, grade)
        tx_hash2 = token_contract.functions.mint(student_addr, reward_wei).transact(
            {"from": admin_acc, "gas": GAS_LIMIT}
        )
        receipt2 = web3.eth.wait_for_transaction_receipt(tx_hash2)
        coins = calculate_reward(grade)
        print(green(f"✓ Minted {coins} GradeCoin(s) as reward! Tx: {receipt2.transactionHash.hex()}"))
    except Exception as e:
        print(red(f"ERROR: Mint reward failed → {e}"))

# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — MINT GRADECOINS
# ══════════════════════════════════════════════════════════════════════════════

def admin_mint_coins():
    print()
    admin_acc = web3.eth.accounts[0]

    recipient_input = input("Recipient wallet address: ").strip()
    try:
        recipient = web3.to_checksum_address(recipient_input)
    except Exception:
        print(red("ERROR: Invalid address."))
        return

    try:
        amount = float(input("Amount of GradeCoins to mint: ").strip())
        if amount <= 0:
            raise ValueError
    except ValueError:
        print(red("ERROR: Amount must be a positive number."))
        return

    try:
        amount_wei = web3.to_wei(amount, "ether")
        tx_hash = token_contract.functions.mint(recipient, amount_wei).transact(
            {"from": admin_acc, "gas": GAS_LIMIT}
        )
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
        print(green(f"✓ Minted {amount} GradeCoin(s) to {recipient}"))
        print(green(f"  Tx: {receipt.transactionHash.hex()}"))
    except Exception as e:
        print(red(f"ERROR: Mint failed → {e}"))

# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — PAUSE / RESUME
# ══════════════════════════════════════════════════════════════════════════════

def admin_pause():
    admin_acc = web3.eth.accounts[0]
    try:
        tx_hash = grades_contract.functions.pause().transact(
            {"from": admin_acc, "gas": GAS_LIMIT}
        )
        web3.eth.wait_for_transaction_receipt(tx_hash)
        status = grades_contract.functions.paused().call()
        print(green(f"✓ Contract paused. Current status → paused = {status}"))
    except Exception as e:
        print(red(f"ERROR: pause() failed → {e}"))

def admin_resume():
    admin_acc = web3.eth.accounts[0]
    try:
        tx_hash = grades_contract.functions.resume().transact(
            {"from": admin_acc, "gas": GAS_LIMIT}
        )
        web3.eth.wait_for_transaction_receipt(tx_hash)
        status = grades_contract.functions.paused().call()
        print(green(f"✓ Contract resumed. Current status → paused = {status}"))
    except Exception as e:
        print(red(f"ERROR: resume() failed → {e}"))

# ══════════════════════════════════════════════════════════════════════════════
# ADMIN PANEL
# ══════════════════════════════════════════════════════════════════════════════

def admin_panel():
    print()
    password = input("Enter admin password: ").strip()
    if password != ADMIN_PASSWORD:
        print(red("ERROR: Wrong password."))
        return

    while True:
        print()
        print(bold("══ Admin Panel ══════════════════════════════════════"))
        print("  [1] Add Grade")
        print("  [2] Mint GradeCoins")
        print("  [3] Pause Contract")
        print("  [4] Resume Contract")
        print("  [0] Back")
        print("─────────────────────────────────────────────────────")
        choice = input("Choice: ").strip()

        if choice == "1":
            admin_add_grade()
        elif choice == "2":
            admin_mint_coins()
        elif choice == "3":
            admin_pause()
        elif choice == "4":
            admin_resume()
        elif choice == "0":
            break
        else:
            print(red("ERROR: Invalid choice."))

# ══════════════════════════════════════════════════════════════════════════════
# MAIN MENU
# ══════════════════════════════════════════════════════════════════════════════

def main_menu():
    while True:
        print()
        print(bold(f"══ Grade System | Welcome, {user_name} ══════════════════"))
        print("  [1] View My Grades")
        print("  [2] Check Balance")
        print("  [3] View Activity History")
        print("  [4] Admin Panel")
        print("  [0] Exit")
        print("─────────────────────────────────────────────────────")
        choice = input("Choice: ").strip()

        if choice == "1":
            view_my_grades()
        elif choice == "2":
            check_balance()
        elif choice == "3":
            view_activity_history()
        elif choice == "4":
            admin_panel()
        elif choice == "0":
            print(green("Goodbye!"))
            sys.exit(0)
        else:
            print(red("ERROR: Invalid choice."))

# ══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print(bold("\n╔═══════════════════════════════════════╗"))
    print(bold("║     Student Grade System on Chain     ║"))
    print(bold("╚═══════════════════════════════════════╝\n"))

    connect()
    choose_account()
    registration_check()
    main_menu()
