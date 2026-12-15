# Anda Tayo

Find a hangout or study spot in Zamboanga City that fits your mood.
Django + MySQL (XAMPP) + Tailwind CSS + Leaflet/OpenStreetMap.

## Quick start (Windows)

You need **Python** (with "Add python.exe to PATH" ticked) and **XAMPP**.

1. Open the **XAMPP Control Panel** and click **Start** next to **MySQL**.
2. Clone the repo:
   ```
   git clone https://github.com/brtlm-ui/ANDA-TAYO.git
   ```
3. Open the `ANDA-TAYO` folder and **double-click `setup.bat`**.
   It creates the `venv`, installs the packages, creates the `andatayo_db` database,
   runs the migrations, loads the demo spots + photos, asks if you want an admin login,
   and starts the site.
4. Open http://127.0.0.1:8000/

**Every day after that:** start MySQL in XAMPP, then double-click **`run.bat`**.
It also applies any new migrations after you `git pull`.

| Page | URL |
|------|-----|
| Discover (home) | http://127.0.0.1:8000/ |
| Browse spots | http://127.0.0.1:8000/spots/ |
| Map explorer | http://127.0.0.1:8000/map/ |
| Admin | http://127.0.0.1:8000/admin/ |

## Manual setup (same thing, step by step)

From the repo folder, with MySQL running in XAMPP:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
C:\xampp\mysql\bin\mysql.exe -u root -e "CREATE DATABASE IF NOT EXISTS andatayo_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
cd AndaTayo
python manage.py migrate
python manage.py seed_demo
python manage.py seed_accounts
python manage.py runserver
```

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
  port 3306 — the XAMPP defaults). If your MySQL root has a password, put it in `PASSWORD`.
- Each person has their own local database. Data you add on your machine (spots, reviews, admin
  accounts) is **not** shared through GitHub — only the code and migrations are.
- Uploaded photos go to `AndaTayo/media/` (not committed). The demo photos are restored by
  `python manage.py seed_demo`.
- Run the tests: `cd AndaTayo` then `python manage.py test core`

## Email configuration

New accounts must verify their email with a 6-digit OTP before they can log in. The code
expires after 5 minutes and can be resent once per minute. For local development, the
verification email is printed to the Django runserver console. To send real email, set
environment variables before starting Django:

```
set EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
set EMAIL_HOST=smtp.example.com
set EMAIL_PORT=587
set EMAIL_HOST_USER=your-account@example.com
set EMAIL_HOST_PASSWORD=your-app-password
set EMAIL_USE_TLS=True
set DEFAULT_FROM_EMAIL=Anda Tayo <no-reply@example.com>
```
