# Anda Tayo

Find a hangout or study spot in Zamboanga City that fits your mood.
Django + MySQL (XAMPP) + Tailwind CSS + Leaflet/OpenStreetMap.

## First-time setup (Windows)

Follow these steps on each computer where you want to run the project. You need an internet connection while installing Python packages.

### 1. Install Python

Install Python 3.12 or newer from [python.org](https://www.python.org/downloads/). In the installer, select **Add python.exe to PATH** before choosing **Install Now**. This lets the setup script find Python from Command Prompt or PowerShell.

Close and reopen your terminal after installation, then check Python is available:

```powershell
python --version
where.exe python
```

The first command should print a Python version. If Windows opens the Microsoft Store or says Python was not found, rerun the installer with **Add python.exe to PATH** enabled, then reopen the terminal.

### 2. Install and start XAMPP MySQL

Install [XAMPP for Windows](https://www.apachefriends.org/). The setup script expects XAMPP at `C:\xampp` and MySQL's default port, `3306`. If you installed it somewhere else, see [Changing the MySQL defaults](#changing-the-mysql-defaults) before continuing.

Open **XAMPP Control Panel** and click **Start** next to **MySQL**. You do not need to start Apache to run this Django project. Leave MySQL running while using the site.

The default project configuration expects a local MySQL server with:

| Setting | Default |
|---|---|
| Host and port | `127.0.0.1:3306` |
| Username | `root` |
| Password | blank |
| Database | `andatayo_db` |

These are local development defaults, not recommended production settings.

### 3. Get the project files

If you have Git installed, open PowerShell in the folder where you keep projects and run:

```powershell
git clone https://github.com/brtlm-ui/ANDA-TAYO.git
cd ANDA-TAYO
```

Alternatively, download the repository as a ZIP from GitHub and extract it. In either case, continue from the project root: the folder that contains `setup.bat`, `run.bat`, and `requirements.txt`.

### 4. Run the one-time setup

With MySQL running, double-click **`setup.bat`** in the project root. If you prefer a terminal, open PowerShell in that folder and run:

```powershell
.\setup.bat
```

The script creates a Python virtual environment named `venv`, installs the packages from `requirements.txt`, creates the `andatayo_db` database if needed, creates the database tables, loads demo spots and photos, and creates development demo accounts. The first package installation can take a few minutes.

When asked **Create an admin login now?**, enter `y` to create a separate Django superuser or `n` to skip it. The script then starts the development server. Keep that terminal window open while you use the site; press **Ctrl+C** in it to stop the server.

Open <http://127.0.0.1:8000/> in your browser. The demo accounts and local admin page are listed below.

### Changing the MySQL defaults

If XAMPP is not installed at `C:\xampp`, edit the `MYSQL` path near the top of `setup.bat` to point to your `mysql.exe` file. For example, if XAMPP is installed on `D:`, the path might be `D:\xampp\mysql\bin\mysql.exe`.

If your MySQL root account has a password, or you use a different MySQL host, port, username, or database, update the database values in `AndaTayo/AndaTayo/settings.py`. The setup script also runs MySQL commands using the default `root` account with no password, so its MySQL commands must be adjusted to match your credentials before running setup. Do not put a real password into a committed README or share it in Git.

## Start the project after setup

Each time you want to use the project:

1. Start **MySQL** in the XAMPP Control Panel.
2. Double-click **`run.bat`**, or run `.\run.bat` from PowerShell in the project root.
3. Open <http://127.0.0.1:8000/> and leave the terminal open while using the site.

`run.bat` activates the existing virtual environment, applies any new database migrations, and starts Django. Stop it with **Ctrl+C**. You do not need to rerun `setup.bat` unless you are setting up the project again or rebuilding the environment.

| Page | URL |
|---|---|
| Discover (home) | <http://127.0.0.1:8000/> |
| Browse spots | <http://127.0.0.1:8000/spots/> |
| Map explorer | <http://127.0.0.1:8000/map/> |
| Admin | <http://127.0.0.1:8000/admin/> |

## Troubleshooting first setup

- **“Python was not found”**: Install Python with **Add python.exe to PATH** enabled, then close and reopen PowerShell and retry.
- **“No matching distribution found for Django>=6.1”** or **“Requires-Python >=3.12”**: The Python interpreter used for installation is older than 3.12. Install Python 3.12 or newer and open a new PowerShell window. If a `venv` folder already exists, rename it first so it is recreated with Python 3.12. From the project root, run:

  ```powershell
  py -3.12 -m venv venv
  .\setup.bat
  ```
- **“XAMPP MySQL not found”**: The script expects `C:\xampp\mysql\bin\mysql.exe`. Change the `MYSQL` path in `setup.bat` if your XAMPP folder is elsewhere.
- **“MySQL is not running” or a connection error**: Start MySQL in XAMPP. If it will not start, another MySQL service may already be using port `3306`.
- **Access denied for `root`**: The project assumes the XAMPP default root account has no password. If yours has a password, update the MySQL commands in `setup.bat` and the database credentials in `AndaTayo/AndaTayo/settings.py`.
- **Address already in use**: Another process is using port `8000`. Stop that process or start Django on another port with `python manage.py runserver 8001` from the `AndaTayo` folder, then open <http://127.0.0.1:8001/>.
- **Setup stopped partway through**: Read the last error in the setup window, fix that issue, and run `setup.bat` again. It is designed to reuse an existing virtual environment and database.

## Manual setup (alternative)

Use this if you want to run each setup command yourself. Open PowerShell in the project root, and make sure MySQL is running in XAMPP first:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
C:\xampp\mysql\bin\mysql.exe -u root -e "CREATE DATABASE IF NOT EXISTS andatayo_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
cd AndaTayo
python manage.py migrate
python manage.py seed_demo
python manage.py seed_accounts
python manage.py runserver
```

If PowerShell blocks activation, use the batch setup instead, or allow scripts only in the current PowerShell process with `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`, then activate the environment again. The virtual environment keeps this project's Python packages separate from other projects on your computer.

## Demo logins (development only)

`python manage.py seed_accounts` creates one account per role (setup.bat runs it for you).
Log in at `/login/` with the email **or** the username. Password for all: `AndaTayo2026!`

| Role | Email | Username | Lands on |
|---|---|---|---|
| Superadmin | superadmin@andatayo.test | superadmin | /dashboard/ (+ Django admin) |
| Admin | admin@andatayo.test | admin | /dashboard/ |
| Spot Owner | owner@andatayo.test | owner | /owner/ (manages Library Coffee + Study) |
| Student | student@andatayo.test | student | back where they were |

Remove them before going online: `python manage.py seed_accounts --remove`.

## Machine learning: mood prediction

The AM/PM check-in uses a trained model to guess the student's mood (Deep Focus, Barkada Energy,
Aesthetic & Shoots or Tipid / Budget). That guess is shown on the map and decides which spots are recommended.

| File | What it does |
|---|---|
| `AndaTayo/ml/dataset/mood_checkins.csv` | Training data: check-in answers + the mood that fits |
| `AndaTayo/ml/dataset/make_synthetic_dataset.py` | Makes the starter (synthetic) dataset |
| `AndaTayo/ml/features.py` | Turns answers into the 20 numbers the model reads (shared by training and Django) |
| `AndaTayo/ml/train.py` | Trains a RandomForestClassifier, prints accuracy, saves `mood_model.pkl` |
| `AndaTayo/core/ml.py` | Loads `mood_model.pkl` once and predicts. Falls back to the old rules if it is missing |

Retrain after changing the dataset:

```
cd AndaTayo\ml
python train.py
```

To use real survey answers, add rows to `mood_checkins.csv` with the same columns and `source=survey`,
then retrain. `scikit-learn` is pinned in `requirements.txt` because the `.pkl` file must be loaded by the
same version that saved it.

## Notes

- Database settings are in `AndaTayo/AndaTayo/settings.py` (`andatayo_db`, user `root`, no password,
  port 3306 — the XAMPP defaults). The initial database is created by `setup.bat` or the manual MySQL command above.
- Each person has their own local database. Data you add on your machine (spots, reviews, admin
  accounts) is **not** shared through GitHub — only the code and migrations are.
- Uploaded photos go to `AndaTayo/media/` (not committed). The demo photos are restored by
  `python manage.py seed_demo`.
- Run the tests: `cd AndaTayo` then `python manage.py test core`

## Email configuration

New accounts must verify their email with a 6-digit OTP before they can log in. The code
expires after 5 minutes and can be resent once per minute. For local development, the
verification email is printed to the Django runserver console.

To configure real SMTP email during first-time setup, answer `y` when `setup.bat` asks
**Configure SMTP email now?** The prompts default to Gmail's `smtp.gmail.com`, port `587`,
and TLS; press Enter to accept those values. Enter your Gmail address and a provider-generated
app password (not your normal account password). The sender display defaults to `Anda Tayo`
with your Gmail address. If you already saved SMTP settings, pressing Enter keeps those values. On first setup,
leaving the Gmail address or app password blank skips SMTP and continues with console email.

### Create a Gmail app password

1. Sign in to the Google Account that will send Anda Tayo email.
2. Open **Google Account > Security** and turn on **2-Step Verification** if it is not already enabled.
3. In Security, open **App passwords**, create one for Anda Tayo, and copy the generated password. If Google does not offer App passwords for your account, follow Google's account-specific guidance.
4. In `setup.bat`, enter your Gmail address as the SMTP username and enter the app password when prompted. If Google displays it in groups, omit the spaces. Do not use your regular Gmail password.

The Gmail address and app password are entered interactively; neither is hardcoded in the project source. They are saved locally in the Git-ignored `email_config.bat` so `run.bat` can reuse them. That file stores the password as plain text, so keep it private and never commit or share it. Answer `n` to keep using the development console backend.
