"""
Member 4 — Blockchain Analyst
Task: Data History Report

Reads GradeAdded events from the blockchain history and prints a clean
text table showing each student's recorded grades and their class average.
"""

import json
import os
import sys
from web3 import Web3

# ── Configuration ──────────────────────────────────────────────────────────────
GANACHE_URL             = "http://127.0.0.1:7545"
GRADES_CONTRACT_ADDRESS = "0xa9A635BE8898a849fc30c4DBc98848112C3753cb"
GRADES_ABI_PATH         = os.path.join("abi", "StudentGradesABI.json")

# ── Colour helpers ─────────────────────────────────────────────────────────────
def cyan(s):   return f"\033[96m{s}\033[0m"
def green(s):  return f"\033[92m{s}\033[0m"
def yellow(s): return f"\033[93m{s}\033[0m"
def bold(s):   return f"\033[1m{s}\033[0m"
def red(s):    return f"\033[91m{s}\033[0m"

def grade_label(avg):
    """Return letter grade for a numeric average."""
    if avg >= 90: return "A"
    if avg >= 80: return "B"
    if avg >= 70: return "C"
    if avg >= 60: return "D"
    return "F"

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

# ── Report logic ───────────────────────────────────────────────────────────────
def run_report(web3, grades_contract):
    latest = web3.eth.block_number
    print(yellow(f"\nScanning blocks 0 → {latest} for grade events…\n"))

    # Collect GradeAdded events from the blockchain
    try:
        events = grades_contract.events.GradeAdded.get_logs(fromBlock=0)
    except Exception as e:
        print(red(f"ERROR: Could not retrieve GradeAdded events → {e}"))
        sys.exit(1)

    if not events:
        print(yellow("No grade events found on the blockchain yet."))
        return

    # Build dict: student_address → {subject → latest_grade}
    # If a student is graded twice in the same subject, keep the latest one
    student_data = {}   # addr → {"name": ..., "subjects": {subject: grade}}

    for evt in events:
        addr    = evt["args"]["student"].lower()
        subject = evt["args"]["subject"]
        grade   = evt["args"]["grade"]

        if addr not in student_data:
            student_data[addr] = {"name": addr[:10] + "…", "subjects": {}}

        student_data[addr]["subjects"][subject] = grade

    # Try to enrich with registered names from contract view
    for addr in list(student_data.keys()):
        try:
            checksum = web3.to_checksum_address(addr)
            name, _, _ = grades_contract.functions.getGrades(checksum).call()
            if name:
                student_data[addr]["name"] = name
        except Exception:
            pass

    # Compute per-student average and collect all unique subjects
    all_subjects = sorted({
        subj
        for data in student_data.values()
        for subj in data["subjects"].keys()
    })

    rows = []
    for addr, data in student_data.items():
        subjects  = data["subjects"]
        grades    = list(subjects.values())
        avg       = sum(grades) / len(grades) if grades else 0
        rows.append({
            "name":     data["name"],
            "addr":     addr,
            "subjects": subjects,
            "avg":      avg,
            "label":    grade_label(avg),
        })

    # Sort by average descending (top performers first)
    rows.sort(key=lambda r: r["avg"], reverse=True)

    # ── Print summary table ────────────────────────────────────────────────────
    col_name  = max(len("Student"), max(len(r["name"]) for r in rows)) + 2
    col_subjs = [max(len(s), 5) for s in all_subjects]
    col_avg   = 7
    col_lbl   = 5

    def make_sep():
        parts = ["-" * (col_name + 2)]
        for cw in col_subjs:
            parts.append("-" * (cw + 2))
        parts.append("-" * (col_avg + 2))
        parts.append("-" * (col_lbl + 2))
        return "+" + "+".join(parts) + "+"

    def make_row(name, subject_vals, avg_str, lbl):
        line = f"| {name:<{col_name}} "
        for i, s in enumerate(all_subjects):
            val = str(subject_vals.get(s, "-"))
            line += f"| {val:^{col_subjs[i]}} "
        line += f"| {avg_str:^{col_avg}} | {lbl:^{col_lbl}} |"
        return line

    sep = make_sep()

    print(bold("  CLASS GRADE HISTORY REPORT"))
    print()
    print(sep)
    # Header
    header = f"| {'Student':<{col_name}} "
    for i, s in enumerate(all_subjects):
        header += f"| {s:^{col_subjs[i]}} "
    header += f"| {'Average':^{col_avg}} | {'Grade':^{col_lbl}} |"
    print(header)
    print(sep)

    # Data rows
    for r in rows:
        avg_str = f"{r['avg']:.1f}"
        print(make_row(r["name"], r["subjects"], avg_str, r["label"]))

    print(sep)
    print()

    # Overall class average
    all_avgs     = [r["avg"] for r in rows]
    class_avg    = sum(all_avgs) / len(all_avgs)
    class_label  = grade_label(class_avg)

    print(f"  Total students : {cyan(str(len(rows)))}")
    print(f"  Class average  : {cyan(f'{class_avg:.1f}')}  ({cyan(class_label)})")
    print()

# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    web3            = connect()
    grades_contract = load_contract(web3, GRADES_CONTRACT_ADDRESS, GRADES_ABI_PATH)
    run_report(web3, grades_contract)
