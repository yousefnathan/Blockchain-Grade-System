from blockchain_connector import web3, get_contract
from reward_system import get_reward_in_wei

contract = get_contract()

# Ganache Accounts
# Account[0] is typically the contract owner/admin
admin = web3.eth.accounts[0]
student = web3.eth.accounts[1]

def send_grade_reward(student_address, grade):
    try:
        # 1. Calculate reward based on grade
        amount_wei = get_reward_in_wei(web3, grade)
        
        print(f"Attempting to mint {web3.from_wei(amount_wei, 'ether')} GC for {grade}%...")

        # 2. Execute Mint (Admin calling the contract)
        tx_hash = contract.functions.mint(student_address, amount_wei).transact({
            'from': admin
        })

        # 3. Wait for confirmation
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
        
        print(f"Success! Transaction Hash: {tx_hash.hex()}")
        print(f"Student New Balance: {web3.from_wei(contract.functions.balanceOf(student_address).call(), 'ether')} GC")

    except Exception as e:
        print(f"Transaction Failed: {e}")

if __name__ == "__main__":
    # Test rewarding a student who got a 95%
    send_grade_reward(student, 95)