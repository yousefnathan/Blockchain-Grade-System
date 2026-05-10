"""
Security & Ownership Transfer Tests — Permanent Report Card
============================================================
This script runs two automated tests:

TEST 1 — Security Test
  Proves that a Normal User (non-admin) gets blocked if they
  try to call addGrade(). Expected result: transaction reverts.
  Prints PASS if blocked, FAIL if it somehow succeeded.

TEST 2 — Ownership Transfer Test
  (1) Admin does an action (pause) — must succeed
  (2) Admin transfers ownership to accounts[2]
  (3) Original admin tries the same action — must FAIL
  (4) New admin tries the same action — must PASS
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
GRADES_ABI_PATH         = os.path.join("abi", "StudentGradesABI.json")
GAS_LIMIT               = 200000

# ── Setup ──────────────────────────────────────────────────────────────────────
def connect():
    web3 = Web3(Web3.HTTPProvider(GANACHE_URL))
    if not web3.is_connected():
        print(red("ERROR: Cannot connect to Ganache. Make sure it is running on port 7545."))
        sys.exit(1)
    print(green("✓ Connected to Ganache"))
    return web3

def load_contract(web3):
    try:
        with open(GRADES_ABI_PATH, "r") as f:
            abi = json.load(f)
    except FileNotFoundError:
        print(red(f"ERROR: ABI file not found → {GRADES_ABI_PATH}"))
        sys.exit(1)
    return web3.eth.contract(
        address=web3.to_checksum_address(GRADES_CONTRACT_ADDRESS),
        abi=abi
    )

def print_result(label, passed):
    status = green("PASS ✓") if passed else red("FAIL ✗")
    print(f"  {label:<45} {status}")

# ══════════════════════════════════════════════════════════════════════════════
# TEST 1 — SECURITY TEST
# ══════════════════════════════════════════════════════════════════════════════

def test_security(web3, contract):
    print()
    print(bold("╔══════════════════════════════════════════════════╗"))
    print(bold("║           TEST 1 — Security Test                ║"))
    print(bold("╚══════════════════════════════════════════════════╝"))
    print()
    print("  Checking: Can a Normal User call addGrade()?")
    print("  Expected : Transaction should REVERT (Not owner)")
    print()

    admin       = web3.eth.accounts[0]
    normal_user = web3.eth.accounts[1]   # Non-admin

    # Make sure accounts[1] is registered so the grade call
    # actually reaches the onlyOwner check, not "Not registered"
    try:
        already = contract.functions.isRegistered(normal_user).call()
        if not already:
            contract.functions.registerUser("TestUser").transact({
                "from": normal_user, "gas": GAS_LIMIT
            })
    except Exception:
        pass

    # Try to addGrade from normal_user — should revert
    blocked = False
    try:
        contract.functions.addGrade(
            normal_user, "Math", 90
        ).transact({
            "from": normal_user,
            "gas": GAS_LIMIT
        })
        # If we reach here, the tx didn't revert — that's a FAIL
        blocked = False
    except Exception:
        # Transaction reverted as expected — PASS
        blocked = True

    print_result("Non-admin blocked from addGrade()", blocked)

    if blocked:
        print()
        print(green("  ✓ Security test passed — onlyOwner modifier is working correctly."))
    else:
        print()
        print(red("  ✗ Security test FAILED — non-admin was able to add a grade!"))

# ══════════════════════════════════════════════════════════════════════════════
# TEST 2 — OWNERSHIP TRANSFER TEST
# ══════════════════════════════════════════════════════════════════════════════

def test_ownership_transfer(web3, contract):
    print()
    print(bold("╔══════════════════════════════════════════════════╗"))
    print(bold("║      TEST 2 — Ownership Transfer Test           ║"))
    print(bold("╚══════════════════════════════════════════════════╝"))
    print()

    original_admin = web3.eth.accounts[0]
    new_admin      = web3.eth.accounts[2]

    print(f"  Original admin : {cyan(original_admin[:20])}…")
    print(f"  New admin      : {cyan(new_admin[:20])}…")
    print()

    # ── Step 1: Original admin does an action (resume to ensure not paused) ──
    print("  [Step 1] Original admin calls resume() — should PASS")
    step1_ok = False
    try:
        # First make sure it's paused so resume makes sense
        contract.functions.pause().transact({"from": original_admin, "gas": GAS_LIMIT})
        web3.eth.wait_for_transaction_receipt(
            contract.functions.resume().transact({"from": original_admin, "gas": GAS_LIMIT})
        )
        step1_ok = True
    except Exception as e:
        print(red(f"    ERROR: {e}"))

    print_result("Original admin can call admin functions", step1_ok)
    print()

    # ── Step 2: Transfer ownership ────────────────────────────────────────────
    print("  [Step 2] Transferring ownership to new admin…")
    transfer_ok = False
    try:
        tx = contract.functions.transferOwnership(new_admin).transact({
            "from": original_admin,
            "gas": GAS_LIMIT
        })
        web3.eth.wait_for_transaction_receipt(tx)
        transfer_ok = True
        print(green(f"    ✓ Ownership transferred to {new_admin[:20]}…"))
    except Exception as e:
        print(red(f"    ERROR: transferOwnership failed → {e}"))

    print_result("transferOwnership() executed successfully", transfer_ok)
    print()

    if not transfer_ok:
        print(red("  Cannot continue tests — ownership transfer failed."))
        return

    # ── Step 3: Original admin should now be BLOCKED ──────────────────────────
    print("  [Step 3] Original admin tries pause() — should FAIL now")
    old_admin_blocked = False
    try:
        contract.functions.pause().transact({
            "from": original_admin,
            "gas": GAS_LIMIT
        })
        old_admin_blocked = False   # tx didn't revert — bad
    except Exception:
        old_admin_blocked = True    # reverted as expected — good

    print_result("Original admin is now blocked", old_admin_blocked)
    print()

    # ── Step 4: New admin should SUCCEED ─────────────────────────────────────
    print("  [Step 4] New admin tries pause() — should PASS now")
    new_admin_works = False
    try:
        tx = contract.functions.pause().transact({
            "from": new_admin,
            "gas": GAS_LIMIT
        })
        web3.eth.wait_for_transaction_receipt(tx)
        new_admin_works = True
    except Exception as e:
        print(red(f"    ERROR: {e}"))

    print_result("New admin can call admin functions", new_admin_works)

    # ── Restore: transfer ownership back to original admin ────────────────────
    print()
    print(yellow("  [Cleanup] Restoring ownership back to original admin…"))
    try:
        # First resume so contract isn't stuck paused
        contract.functions.resume().transact({"from": new_admin, "gas": GAS_LIMIT})
        tx = contract.functions.transferOwnership(original_admin).transact({
            "from": new_admin,
            "gas": GAS_LIMIT
        })
        web3.eth.wait_for_transaction_receipt(tx)
        print(green("  ✓ Ownership restored to original admin."))
    except Exception as e:
        print(yellow(f"  ⚠ Could not restore ownership → {e}"))

    # ── Final summary ─────────────────────────────────────────────────────────
    all_passed = step1_ok and transfer_ok and old_admin_blocked and new_admin_works
    print()
    if all_passed:
        print(green("  ✓ Ownership transfer test passed — all 4 steps correct."))
    else:
        print(red("  ✗ Ownership transfer test had failures — check output above."))

# ══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print(bold("\n╔═══════════════════════════════════════╗"))
    print(bold("║     Automated Security Tests          ║"))
    print(bold("║     Permanent Report Card             ║"))
    print(bold("╚═══════════════════════════════════════╝"))

    web3     = connect()
    contract = load_contract(web3)

    test_security(web3, contract)
    test_ownership_transfer(web3, contract)

    print()
    print(bold("═" * 52))
    print(bold("  All tests completed."))
    print(bold("═" * 52))
    print()
