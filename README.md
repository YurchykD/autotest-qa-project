# 🔍 Autotests Project

Automated testing project for **Web & API** parts of a crypto casino platform.  
The project supports **multiple environments**, **MFA login**, **Allure reports**, and is **CI-ready**.

---

## 📁 Project Structure

```
autotests-project/
├── .github/                # GitHub Actions (CI)
├── tests/
│   ├── api/                # API tests (pytest + requests)
│   ├── admin/              # Admin API tests
│   ├── ui/                 # UI tests (Playwright)
│   ├── helpers/            # Reusable helpers (auth, data factory, etc.)
│   ├── repository/         # API abstraction / repositories
│   └── ui/                 # UI tests
├── .env                    # Local environment variables (NOT committed)
├── .gitignore
├── conftest.py             # Pytest fixtures & environment handling
├── requirements.txt        # Python dependencies
├── README.md
```

---

## ⚙️ Requirements

- **Python 3.10+**
- **pip**
- **Allure CLI** (for reports)
- **Playwright browsers** (for UI tests)

---

## 🚀 Getting Started

### 1️⃣ Clone the repository
```bash
git clone https://github.com/yourname/autotests-project.git
cd autotests-project
```

---

### 2️⃣ Create & activate virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### 3️⃣ Install dependencies
```bash
pip install -r requirements.txt
playwright install
```

---

## 🔐 Environment Configuration

### Local `.env` file (NOT committed)

Create a `.env` file in the project root:

```env
TEST_ENV=testing
SITE=site_a

# Per-environment values (optionally override per site: SITE_A_TESTING_API_BASE_URL, ...)
TESTING_API_BASE_URL=https://api.testing.example.com
TESTING_UI_BASE_URL=https://testing.example.com

TESTING_MAIN_EMAIL=main.user@example.com
TESTING_MAIN_PASSWORD=********
TESTING_MAIN_NAME=main_user
TESTING_MAIN_USER_ID=1001
TESTING_MAIN_CODE=AFFILIATE_CODE

TESTING_TARGET_EMAIL=target.user@example.com
TESTING_TARGET_PASSWORD=********
TESTING_TARGET_NAME=target_user
TESTING_TARGET_USER_ID=1002

TESTING_DEPOSIT_ADDRESS=********
MFA_TOTP_SECRET_TESTING=********

# Same set of variables with STAGING_ / PRODUCTION_ prefixes for other environments
```

> In CI, these values are provided via **GitHub Secrets**.
> Note: this project was built for a commercial product; all company-specific data (domains, accounts, secrets) has been removed.

---

## ▶️ Running Tests

### Run all tests
```bash
pytest
```

### Run API tests only
```bash
pytest tests/api
```

### Run UI tests only
```bash
pytest tests/ui
```

---

## 🌍 Run Tests on Different Environments

```bash
pytest --env=testing
pytest --env=staging
pytest --env=production
```

### Examples
```bash
pytest tests/api --env=testing --site=site_a
pytest tests/api --env=testing --site=site_b
pytest tests/api --env=staging --site=site_a
pytest tests/api --env=staging --site=site_b
```

---

## 📊 Allure Reports

### Generate report
```bash
#testing
pytest tests/api --env=testing --site=site_b --alluredir=allure-results
pytest tests/admin --env=testing --site=site_b --alluredir=allure-results
pytest tests/ui/tests --env=testing --site=site_b --alluredir=allure-results

#staging
pytest tests/api --env=staging --site=site_b --alluredir=allure-results
pytest tests/admin --env=staging --site=site_b --alluredir=allure-results
pytest tests/ui/tests --env=staging --site=site_b --alluredir=allure-results
```

### Open report
```bash
allure serve allure-results
```

### Clean old reports
```bash
rm -rf allure-results
```

### Examples
```bash
pytest tests/api/test_login.py --env=testing --site=site_a --alluredir=allure-results
allure serve allure-results
```

---

## 🔑 Key Features

- ✅ API & UI tests
- ✅ MFA login support (TOTP)
- ✅ Dynamic test users (numeric UUID, CI-safe)
- ✅ Environment-based execution
- ✅ Allure reporting
- ✅ CI-ready architecture (GitHub Actions)

---

## 🔄 Git Workflow

### Push changes
```bash
git status
git add .
git commit -m ""
git push origin main
```

### Pull latest changes
```bash
git checkout main
git fetch origin
git merge origin/main
```

Or reset local state:
```bash
git reset --hard origin/main
```

### Playwright
```
playwright codegen https://testing.example.com/   
```
---

## 📦 Tech Stack

- `pytest` — test framework
- `requests` — API testing
- `playwright` — UI testing
- `allure-pytest` — reporting
- `python-dotenv` — environment handling
- `Python 3.10+`

---

## 🧩 TODO / Next Steps

- [ ] Finalize GitHub Actions CI workflow
- [ ] Publish Allure reports via GitHub Pages
- [ ] Add test markers (smoke / regression)
- [ ] WebSocket testing (optional)

---

> ✍️ Author: **Yurchyk Dmytro**  
> 📅 Last updated: **2026-05**
