


# 🎓 Permanent Report Card
**Blockchain-Based Student Grade Management System**

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![Solidity](https://img.shields.io/badge/Solidity-0.8.0-363636?logo=solidity&logoColor=white)](https://soliditylang.org/) [![Ganache](https://img.shields.io/badge/Ganache-7.x-1E1E1E?logo=ethereum&logoColor=white)](https://trufflesuite.com/ganache/) [![Web3.py](https://img.shields.io/badge/Web3.py-5.0+-black?logo=ethereum&logoColor=white)](https://web3py.readthedocs.io/) [![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

*Immutable academic records. Transparent rewards. Decentralized trust.*



---

## 🌟 Overview
A decentralized, immutable student grade management system designed to store academic records permanently on a private Ethereum blockchain. Engineered using **Solidity** smart contracts, **Python** (`web3.py`), and **Ganache**, this system ensures data integrity, transparent reward distribution via an ERC-20 token (GradeCoin), and strict role-based access control.

---

## ✨ Key Features

- 🔒 **Immutable Academic Records**: Cryptographically secured on-chain records prevent unauthorized alterations, deletions, or tampering.
- 🪙 **Automated Incentive Mechanism**: Students are instantly rewarded with GradeCoin (ERC-20) proportional to their academic performance.
- 🛡️ **Strict RBAC**: Administrative privileges are restricted to the contract owner, ensuring only authorized personnel can modify records.
- ⏸️ **Emergency Circuit Breaker**: Pausable functionality allows administrators to halt grade submissions during critical events.
- 📊 **Comprehensive Analytics**: Built-in administrative dashboards, historical reports, balance snapshots, and real-time monitoring.

---

## 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Blockchain Network** | Ganache (Local Ethereum Environment) |
| **Smart Contracts** | Solidity 0.8.0 (ERC-20, Ownable, Pausable) |
| **Backend / CLI** | Python 3.8+ utilizing `web3.py` |
| **Contract ABI** | JSON interfaces generated via Remix IDE |
| **Testing** | Custom Python validation scripts |

---

## 🏗️ System Architecture

```mermaid
graph TD
    User[👤 Student / Admin] -->|CLI / Python Scripts| Backend[🐍 Python Backend]
    Backend -->|JSON-RPC| Ganache[⛓️ Ganache Local Blockchain]
    Ganache -->|Executes| SG[📜 StudentGrades.sol]
    SG -->|Mints/Transfers| GC[🪙 GradeCoin.sol]
```

---

## 🚀 Quick Start

### Prerequisites
- **Ganache** (v7.x or later) – [Download](https://trufflesuite.com/ganache/)
- **Python** (3.8+) with `pip`
- **Git**

### 1. Clone & Install
```bash
git clone https://github.com/yourusername/permanent-report-card.git
cd permanent-report-card
pip install web3
```

### 2. Initialize Local Blockchain
Launch **Ganache** (Quickstart) and ensure the RPC server is running on:
`http://127.0.0.1:7545`

### 3. Deploy Smart Contracts
> [!NOTE]
> The contracts are pre-deployed in the provided configuration. If you need to redeploy via Remix IDE, deploy `token.sol` first, then `smart_contract.sol` (passing the token address to the constructor). Update the addresses in the Python scripts accordingly.

**Current Deployment Addresses:**
- `StudentGrades`: `0xa9A635BE8898a849fc30c4DBc98848112C3753cb`
- `GradeCoin`: `0x66716aB6111B49339dB8f6538b7D0cc7A32D7Dbf`

### 4. Seed Test Data
Populate the blockchain with synthetic student data:
```bash
python setup_script.py
```

### 5. Launch the Application
```bash
python main.py
```

---

## 🖥️ Usage Guide

### 👤 Student Operations
| Command | Action |
| :---: | :--- |
| `[1]` | **View My Grades** – Retrieve academic records. |
| `[2]` | **Check Balance** – View GradeCoin and ETH balances. |
| `[3]` | **View Activity** – Review on-chain transaction history. |
| `[4]` | **Admin Panel** – Access administrative interface. |
| `[0]` | **Exit** – Terminate session. |

### 🛠️ Administrative Operations
> [!IMPORTANT]
> **Default Admin Passphrase:** `admin123`  
> The administrator is strictly mapped to **Ganache Account[0]**.

| Command | Action |
| :---: | :--- |
| `[1]` | **Add Grade** – Record a grade (0-100) and auto-mint rewards. |
| `[2]` | **Mint Tokens** – Manually distribute GradeCoins. |
| `[3]` | **Pause Contract** – Halt all grade submissions. |
| `[4]` | **Resume Contract** – Re-enable submissions. |

**🪙 GradeCoin Reward Matrix:**
| Grade | 90-100 | 80-89 | 70-79 | < 70 |
| :--- | :---: | :---: | :---: | :---: |
| **Reward** | 100 GC | 50 GC | 20 GC | 5 GC |

---

## 📊 Analytics & Reporting

Run the unified analytics tool for an interactive menu:
```bash
python analysis.py
```

Or run standalone modules:
- `python admin_dashboard.py` – High-level system metrics & top active addresses.
- `python data_history_report.py` – Detailed tabular grade reports & class averages.
- `python balance_snapshot_exporter.py` – Exports all network balances to `balance_snapshot.csv`.
- `python live_alert.py` – Real-time console alerts for newly mined blocks.

---

## 📜 Smart Contract Architecture

### `StudentGrades.sol`
- **Core**: Manages registration, grade entry, and pausing.
- **Events**: `GradeAdded`, `UserRegistered`, `BatchGradesAdded`, `Paused`, `Resumed`.
- **Inheritance**: OpenZeppelin `Ownable` + Custom `Pausable`.

### `GradeCoin.sol`
- **Standard**: Fully compliant ERC-20 token.
- **Access**: Minting restricted to the contract owner.
- **Config**: 18 decimal places.

---

## 🧪 Security & Testing

Validate access controls and ownership transfers:
```bash
python tests.py
```
*Checks include non-admin access prevention and ownership transfer validation.*

---

## 📂 Project Structure

```text
permanent-report-card/
├── abi/                      # Contract ABIs (JSON)
├── contracts/                # Solidity source code
├── main.py                   # Primary CLI application
├── setup_script.py           # Synthetic data initialization
├── analysis.py               # Unified analytics menu
├── admin_dashboard.py        # Administrative statistics
├── data_history_report.py    # Historical grade reporting
├── balance_snapshot_exporter.py # CSV balance exporter
├── live_alert.py             # Real-time block monitoring
├── tests.py                  # Security and validation tests
├── utils.py                  # Utility functions
├── reward_system.py          # Token reward logic
├── transaction_sender.py     # Transaction execution helper
├── blockchain_connector.py   # Web3 network manager
└── README.md                 # Project documentation
```

---

## 📦 Repository Management

> [!TIP]
> **Commit Best Practices:** Include all `.py`, `.sol`, and `.json` files. Exclude compiled bytecode, environment secrets, and generated outputs.

**Standard `.gitignore`:**
```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
.venv/
venv/

# Environment & Secrets
.env
.env.local

# Generated Outputs
balance_snapshot.csv

# IDE & OS
.vscode/
.idea/
.DS_Store
```

---

## 📄 License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for details.

---

## 🙌 Acknowledgements

- Backend integration powered by [web3.py](https://web3py.readthedocs.io/).
- Smart contract architectures inspired by [OpenZeppelin](https://openzeppelin.com/).
- Developed as an educational initiative to demonstrate enterprise-grade Web3 applications.