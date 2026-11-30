# Git & GitHub Installation Guide — Scania APS Failure Prediction

*(Step-by-step instructions assuming zero prior setup. Verified from scratch on a clean clone.)*

---

## Step 1: Install & Verify Git

1. **Download & Install Git:**
   - **Windows:** [https://git-scm.com/download/win](https://git-scm.com/download/win) *(keep default installer options, including "Git from the command line")*
   - **macOS:** `xcode-select --install` or [https://git-scm.com/download/mac](https://git-scm.com/download/mac)
   - **Linux (Ubuntu/Debian):** `sudo apt update && sudo apt install -y git`
2. **Verify Git is working:**
   ```powershell
   git --version
   # Verified on this machine: git version 2.55.0.windows.3
   ```
3. **Optional one-time identity setup (if making commits later):**
   ```powershell
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```

---

## Step 2: Install Python (3.11+ / 3.13 Verified)

- Download from [https://www.python.org/downloads/](https://www.python.org/downloads/)
- **Windows Important:** Check **"Add python.exe to PATH"** on the first installer screen.
- Verify:
  ```powershell
  python --version
  ```

---

## Step 3: Clone the Project from GitHub

> **Critical Branch Note:** The Scania APS project lives inside `scania_aps_failure_prediction/` on branch **`scania-aps-prediction`** (the default `main` branch holds only Prohori AI). Always pass `-b scania-aps-prediction`!

1. **Test remote GitHub access (optional check):**
   ```powershell
   git ls-remote https://github.com/rahat4528/prohori-ai.git refs/heads/scania-aps-prediction
   ```
2. **Clone from GitHub & open the Scania project folder:**
   ```powershell
   git clone -b scania-aps-prediction https://github.com/rahat4528/prohori-ai.git
   cd prohori-ai/scania_aps_failure_prediction
   ```
3. **Confirm datasets are already included (~56.6 MB CSVs):**
   - `aps_failure_training_set.csv` (`60,000` trucks, `171` columns)
   - `aps_failure_test_set.csv` (`16,000` trucks, `171` columns)
   - Backup official UCI dataset link: [https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks](https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks)

---

## Step 4: Create Virtual Environment & Install Packages

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install ipykernel nbconvert
```

**macOS / Linux (`bash` / `zsh`):**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install ipykernel nbconvert
```

*(Note: No `.env` file, API keys, or cloud accounts are needed!)*

---

## Step 5: Run the Notebook End-to-End

**Headless CLI Execution (Recommended — avoids global PATH Python collisions):**
```powershell
# Windows PowerShell:
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 scania_aps_failure_prediction.ipynb

# macOS / Linux:
.venv/bin/python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 scania_aps_failure_prediction.ipynb
```

**Interactive UI (VS Code or JupyterLab):**
- Install optional Jupyter UI (`pip install jupyter`), open `scania_aps_failure_prediction.ipynb`, pick `.venv` (`Python 3`), and click **Restart & Run All**.
- Expected runtime: **~4 to 8 minutes** (`231.6s` / `3.86 min` baseline).
