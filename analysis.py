import json
import os
import sys
import csv
from collections import defaultdict
from web3 import Web3

# ── Colour helpers ─────────────────────────────────────────────────────────────
def red(msg):    return f"\033[91m{msg}\033[0m"
def green(msg):  return f"\033[92m{msg}\033[0m"
def yellow(msg): return f"\033[93m{msg}\033[0m"
def cyan(msg):   return f"\033[96m{msg}\033[0m"
def bold(msg):   return f"\033[1m{msg}\033[0m"

# ── Config ─────────────────────────────────────────────────────────────────────
GANACHE_URL             = "http://127.0.0.1:7545"
GRADES_CONTRACT_ADDRESS = "0xa9A635BE8898a849fc30c4DBc98848112C3753cb"
TOKEN_CONTRACT_ADDRESS  = "0x66716aB6111B49339dB8f6538b7D0cc7A32D7Dbf"
GRADES_ABI_PATH         = os.path.join("abi", "StudentGradesABI.json")
TOKEN_ABI_PATH          = os.path.join("abi", "GradeCoinABI.json")
CSV_OUTPUT              = "balance_snapshot.csv"
GAS_LIMIT               = 200000

# ── Globals ────────────────────────────────────────────────────────────────────
web3            = None
grades_contract = None
token_contract  = None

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

# ── Helper: جمع كل GradeAdded events من block 0 للأخير ──────────────────────
def fetch_grade_events():
    events = []
    try:
        latest = web3.eth.block_number
        for block_num in range(latest + 1):
            try:
                block = web3.eth.get_block(block_num, full_transactions=True)
                for tx in block.transactions:
                    to = (tx.get("to") or "").lower()
                    if to == GRADES_CONTRACT_ADDRESS.lower():
                        receipt = web3.eth.get_transaction_receipt(tx["hash"])
                        for log in receipt.logs:
                            try:
                                parsed = grades_contract.events.GradeAdded().process_log(log)
                                events.append({
                                    "student": parsed["args"]["student"],
                                    "subject": parsed["args"]["subject"],
                                    "grade":   parsed["args"]["grade"],
                                    "block":   block_num,
                                })
                            except Exception:
                                continue
            except Exception:
                continue
    except Exception as e:
        print(red(f"ERROR: Cannot scan blocks → {e}"))
    return events

# ── Helper: جمع كل addresses من البلوكات + Ganache ───────────────────────────
def collect_all_addresses():
    addresses = set()
    try:
        for acc in web3.eth.accounts:
            addresses.add(web3.to_checksum_address(acc))
    except Exception:
        pass

    try:
        latest = web3.eth.block_number
        for block_num in range(latest + 1):
            try:
                block = web3.eth.get_block(block_num, full_transactions=True)
                for tx in block.transactions:
                    frm = tx.get("from") or ""
                    to  = tx.get("to")   or ""
                    if frm:
                        addresses.add(web3.to_checksum_address(frm))
                    if to:
                        try:
                            addresses.add(web3.to_checksum_address(to))
                        except Exception:
                            pass
            except Exception:
                continue
    except Exception:
        pass

    return addresses

# ── Helper: Letter Grade ──────────────────────────────────────────────────────
def letter_grade(avg):
    if avg >= 90: return "A"
    if avg >= 80: return "B"
    if avg >= 70: return "C"
    if avg >= 60: return "D"
    return "F"

# ── Helper: رسم separator ────────────────────────────────────────────────────
def sep(char="─", width=55):
    print(char * width)

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE 1 — ADMIN DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════

def admin_dashboard():
    print()
    print(bold("══ [1] Admin Dashboard ══════════════════════════════"))

    # ── Current Admin ─────────────────────────────────────────────────────────
    try:
        admin_address = grades_contract.functions.getAdmin().call()
    except Exception:
        try:
            admin_address = grades_contract.functions.owner().call()
        except Exception:
            admin_address = "N/A"
    print(f"  Current Admin          : {cyan(admin_address)}")

    # ── Total Supply ──────────────────────────────────────────────────────────
    try:
        supply_wei = token_contract.functions.totalSupply().call()
        supply_gc  = float(web3.from_wei(supply_wei, "ether"))
        print(f"  GradeCoin Total Supply : {cyan(f'{supply_gc:,.2f} GC')}")
    except Exception as e:
        print(red(f"  ERROR: totalSupply failed → {e}"))
        supply_gc = 0

    # ── Scan blocks: عدد transactions + عدد الطلاب من GradeAdded events ──────
    print(yellow("  Scanning blockchain…"))
    try:
        latest      = web3.eth.block_number
        total_txs   = 0
        tx_counter  = defaultdict(int)
        graded_students = set()

        for block_num in range(latest + 1):
            try:
                block = web3.eth.get_block(block_num, full_transactions=True)
                for tx in block.transactions:
                    to  = (tx.get("to")   or "").lower()
                    frm = (tx.get("from") or "").lower()

                    if to == GRADES_CONTRACT_ADDRESS.lower():
                        total_txs += 1
                        tx_counter[frm] += 1

                        receipt = web3.eth.get_transaction_receipt(tx["hash"])
                        for log in receipt.logs:
                            try:
                                parsed = grades_contract.events.GradeAdded().process_log(log)
                                graded_students.add(parsed["args"]["student"].lower())
                            except Exception:
                                continue
            except Exception:
                continue

        print(f"  Students with grades   : {cyan(str(len(graded_students)))}")
        print(f"  Total txs on contract  : {cyan(str(total_txs))}")

    except Exception as e:
        print(red(f"  ERROR: Block scan failed → {e}"))
        tx_counter = defaultdict(int)

    # ── Top 3 addresses ───────────────────────────────────────────────────────
    try:
        if tx_counter:
            top3 = sorted(tx_counter.items(), key=lambda x: x[1], reverse=True)[:3]
            print()
            print(bold("  Top 3 most active addresses:"))
            c1, c2 = 44, 6
            print(f"  +{'-'*(c1+2)}+{'-'*(c2+2)}+")
            print(f"  | {'Address':<{c1}} | {'Txs':^{c2}} |")
            print(f"  +{'-'*(c1+2)}+{'-'*(c2+2)}+")
            for addr, count in top3:
                print(f"  | {addr:<{c1}} | {count:^{c2}} |")
            print(f"  +{'-'*(c1+2)}+{'-'*(c2+2)}+")
        else:
            print(yellow("  No transactions found on grades contract yet."))
    except Exception as e:
        print(red(f"  ERROR: Top 3 failed → {e}"))

    sep()

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE 2 — DATA HISTORY REPORT
# ══════════════════════════════════════════════════════════════════════════════

def data_history_report():
    print()
    print(bold("══ [2] Data History Report ══════════════════════════"))
    print(yellow("  Reading GradeAdded events from blockchain…"))

    try:
        events = fetch_grade_events()
    except Exception as e:
        print(red(f"  ERROR: Could not fetch events → {e}"))
        return

    if not events:
        print(yellow("  No GradeAdded events found yet."))
        sep()
        return

    # ── تجميع الدرجات لكل طالب ───────────────────────────────────────────────
    student_data = defaultdict(lambda: {"subjects": [], "grades": []})
    for ev in events:
        addr = ev["student"]
        student_data[addr]["subjects"].append(ev["subject"])
        student_data[addr]["grades"].append(ev["grade"])

    # ── طباعة الجدول ─────────────────────────────────────────────────────────
    try:
        c1 = 44
        c2 = 28
        c3 = 22
        c4 = 9
        c5 = 7

        header_sep = f"+{'-'*(c1+2)}+{'-'*(c2+2)}+{'-'*(c3+2)}+{'-'*(c4+2)}+{'-'*(c5+2)}+"
        print()
        print(header_sep)
        print(f"| {'Student Address':<{c1}} | {'Subjects':<{c2}} | {'Grades':<{c3}} | {'Average':^{c4}} | {'Grade':^{c5}} |")
        print(header_sep)

        all_avgs = []
        for addr, data in student_data.items():
            subjects = data["subjects"]
            grades   = data["grades"]
            avg      = sum(grades) / len(grades)
            letter   = letter_grade(avg)
            all_avgs.append(avg)

            subj_str  = ", ".join(subjects)
            grade_str = ", ".join(str(g) for g in grades)

            # تقطيع النص لو طويل
            subj_str  = subj_str[:c2]  if len(subj_str)  > c2  else subj_str
            grade_str = grade_str[:c3] if len(grade_str) > c3 else grade_str

            print(f"| {addr:<{c1}} | {subj_str:<{c2}} | {grade_str:<{c3}} | {avg:^{c4}.1f} | {letter:^{c5}} |")

        print(header_sep)

        # ── Class summary ─────────────────────────────────────────────────────
        if all_avgs:
            class_avg = sum(all_avgs) / len(all_avgs)
            print()
            print(f"  Total students : {cyan(str(len(student_data)))}")
            print(f"  Class average  : {cyan(f'{class_avg:.1f}')}  →  Letter: {cyan(letter_grade(class_avg))}")

    except Exception as e:
        print(red(f"  ERROR: Could not print table → {e}"))

    sep()

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE 3 — BALANCE SNAPSHOT (CSV)
# ══════════════════════════════════════════════════════════════════════════════

def balance_snapshot():
    print()
    print(bold("══ [3] Balance Snapshot ══════════════════════════════"))
    print(yellow("  Collecting all addresses…"))

    try:
        addresses = collect_all_addresses()
    except Exception as e:
        print(red(f"  ERROR: Could not collect addresses → {e}"))
        return

    if not addresses:
        print(yellow("  No addresses found."))
        sep()
        return

    rows = []
    print(yellow(f"  Fetching balances for {len(addresses)} addresses…"))

    for addr in sorted(addresses):
        try:
            gc_wei  = token_contract.functions.balanceOf(addr).call()
            gc_bal  = float(web3.from_wei(gc_wei, "ether"))
            eth_wei = web3.eth.get_balance(addr)
            eth_bal = round(float(web3.from_wei(eth_wei, "ether")), 6)
            rows.append({
                "Account Address":    addr,
                "Grade Coin Balance": f"{gc_bal:.2f}",
                "ETH Balance":        f"{eth_bal:.6f}",
            })
        except Exception as e:
            print(red(f"  WARNING: Could not fetch balance for {addr} → {e}"))
            continue

    # ── حفظ الـ CSV ───────────────────────────────────────────────────────────
    try:
        with open(CSV_OUTPUT, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["Account Address", "Grade Coin Balance", "ETH Balance"])
            writer.writeheader()
            writer.writerows(rows)
        print(green(f"  ✓ Saved {len(rows)} rows → {CSV_OUTPUT}"))
    except Exception as e:
        print(red(f"  ERROR: Could not save CSV → {e}"))
        return

    # ── Preview أول 10 صفوف ───────────────────────────────────────────────────
    print()
    print(bold("  Preview (first 10 rows):"))
    c1, c2, c3 = 44, 18, 14
    table_sep = f"  +{'-'*(c1+2)}+{'-'*(c2+2)}+{'-'*(c3+2)}+"
    print(table_sep)
    print(f"  | {'Account Address':<{c1}} | {'GC Balance':>{c2}} | {'ETH Balance':>{c3}} |")
    print(table_sep)
    for row in rows[:10]:
        addr = row["Account Address"]
        gc   = row["Grade Coin Balance"]
        eth  = row["ETH Balance"]
        print(f"  | {addr:<{c1}} | {gc:>{c2}} | {eth:>{c3}} |")
    print(table_sep)

    if len(rows) > 10:
        print(yellow(f"  … and {len(rows) - 10} more rows in {CSV_OUTPUT}"))

    sep()

# ══════════════════════════════════════════════════════════════════════════════
# FEATURE 4 — ACTIVITY HISTORY
# ══════════════════════════════════════════════════════════════════════════════

def categorise_action(tx):
    to = (tx.get("to") or "").lower()
    if to == GRADES_CONTRACT_ADDRESS.lower():
        return "Grade/Register"
    if to == TOKEN_CONTRACT_ADDRESS.lower():
        return "Token Mint"
    return "ETH Transfer"

def activity_history():
    print()
    print(bold("══ [4] Activity History ══════════════════════════════"))

    addr_input = input("  Enter wallet address: ").strip()
    try:
        target = web3.to_checksum_address(addr_input)
    except Exception:
        print(red("  ERROR: Invalid address."))
        sep()
        return

    print(yellow("  Scanning all blocks…"))

    try:
        latest = web3.eth.block_number
        rows   = []

        for block_num in range(latest + 1):
            try:
                block = web3.eth.get_block(block_num, full_transactions=True)
                for tx in block.transactions:
                    frm = (tx.get("from") or "").lower()
                    to  = (tx.get("to")   or "").lower()
                    if frm == target.lower() or to == target.lower():
                        action = categorise_action(tx)
                        value  = round(float(web3.from_wei(tx.get("value", 0), "ether")), 6)
                        rows.append((block_num, action, value))
            except Exception:
                continue

    except Exception as e:
        print(red(f"  ERROR: Block scan failed → {e}"))
        sep()
        return

    if not rows:
        print(yellow(f"  No transactions found for {target}"))
        sep()
        return

    c1, c2, c3 = 7, 16, 12
    table_sep = f"  +{'-'*(c1+2)}+{'-'*(c2+2)}+{'-'*(c3+2)}+"
    print()
    print(table_sep)
    print(f"  | {'Block':^{c1}} | {'Action Type':<{c2}} | {'Value (ETH)':>{c3}} |")
    print(table_sep)
    for block_num, action, value in rows:
        print(f"  | {block_num:^{c1}} | {action:<{c2}} | {value:>{c3}.6f} |")
    print(table_sep)
    print()
    print(f"  Total transactions found: {cyan(str(len(rows)))}")

    sep()

# ══════════════════════════════════════════════════════════════════════════════
# MAIN MENU
# ══════════════════════════════════════════════════════════════════════════════

def main_menu():
    while True:
        print()
        print(bold("╔═══════════════════════════════════════════╗"))
        print(bold("║     Blockchain Analysis Tool              ║"))
        print(bold("╚═══════════════════════════════════════════╝"))
        print("  [1] Admin Dashboard")
        print("  [2] Data History Report")
        print("  [3] Balance Snapshot  (saves CSV)")
        print("  [4] Activity History  (search by address)")
        print("  [0] Exit")
        print("─────────────────────────────────────────────")
        choice = input("Choice: ").strip()

        if   choice == "1": admin_dashboard()
        elif choice == "2": data_history_report()
        elif choice == "3": balance_snapshot()
        elif choice == "4": activity_history()
        elif choice == "0":
            print(green("Goodbye!"))
            sys.exit(0)
        else:
            print(red("ERROR: Invalid choice."))

# ══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    connect()
    main_menu()
