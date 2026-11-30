# Job Application Tracker

A clean, full-stack web application built with **Python Flask** and **PostgreSQL** to organize your job search, track application statuses, monitor upcoming follow-ups, and receive daily email reminders via **Vercel Cron Jobs**.

## Live Demo

- **Live App:** https://job-application-tracker-eta-sand.vercel.app

## Screenshots

- **Applications List:** `[Add screenshot of the Applications page]`
- **Dashboard & Follow-ups:** `[Add screenshot of the Dashboard page]`
- **Add / Edit Form:** `[Add screenshot of the Add/Edit form]`

## Features

- **Add, Edit, and Delete Applications:** Track company, role, status (`Applied`, `Interview`, `Rejected`, `Offer`), applied date, follow-up date, job link, and notes with server-side validation and delete confirmation.
- **Newest-First List View:** Quickly scan your most recent applications.
- **Search & Status Filter:** Filter by company name and/or application status.
- **Quick Status Dropdown:** Update an application's status directly from the table.
- **Dashboard Summary:** View total applications, counts per status, and a highlighted list of follow-ups due today or overdue.
- **Automated Daily Email Reminders:** Sends one summary email via Gmail SMTP when follow-ups are due today or overdue, triggered by a secured Vercel daily cron route (`/api/cron/send-reminders`).
- **Test Email Button:** Verify your Gmail SMTP configuration right from the dashboard.

## Tech Stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy
- **Database:** PostgreSQL (Neon in production) / SQLite (automatic fallback for local testing), `psycopg2-binary`
- **Email:** Python built-in `smtplib` (Gmail SMTP over SSL)
- **Frontend:** Jinja2 HTML templates + plain CSS
- **Config & Deployment:** `python-dotenv`, Vercel Serverless Functions & Vercel Cron Jobs

## Project Structure

```text
.
├── app.py                  # Flask app instance, routes, and DB setup
├── models.py               # SQLAlchemy Application model & valid statuses
├── email_utils.py          # Gmail SMTP helper using App Password
├── reminders.py            # Query due/overdue follow-ups & send summary email
├── requirements.txt        # Python dependencies
├── vercel.json             # Daily Vercel Cron configuration
├── .env.example            # Template for environment variables
├── .gitignore              # Ignores .env, venv/, and *.db
├── static/
│   └── style.css           # Application styling
└── templates/
    ├── base.html           # Shared layout and navbar
    ├── index.html          # Applications list, search/filter, quick status
    ├── form.html           # Add & edit application form
    └── dashboard.html      # Summary counts, due follow-ups, test email button
```

---

## Run Locally (Step by Step)

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd <your-repo-folder>
   ```

2. **Create and activate a virtual environment**
   - On Windows (PowerShell):
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - On macOS / Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create your `.env` file**
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
   - Leave `DATABASE_URL` empty or remove it if you want to test locally with SQLite (`applications.db` will be created automatically).
   - Fill in `SECRET_KEY`, `CRON_SECRET`, `EMAIL_ADDRESS`, and `EMAIL_APP_PASSWORD` (see the Gmail setup section below).

5. **Run the Flask development server**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser. Tables are created automatically on first run.

---

## How to Set Up a Gmail App Password

Gmail blocks regular account passwords for SMTP. You must generate a 16-character **App Password**:

1. Sign in to your Google Account at [myaccount.google.com](https://myaccount.google.com/).
2. Go to **Security** and turn on **2-Step Verification** (required before App Passwords appear).
3. In the Google Account search bar, search for **App passwords** and open it.
4. Enter an app name such as `Job Application Tracker` and click **Create**.
5. Copy the 16-character password shown on screen.
6. Set it in `.env` (and later in Vercel):
   - `EMAIL_ADDRESS=your.email@gmail.com`
   - `EMAIL_APP_PASSWORD=your16charpassword`
7. Start the app, visit `/dashboard`, and click **Send Test Email** to confirm it works.

---

## How to Set Up Neon Postgres

1. Create a free account at [neon.tech](https://neon.tech/).
2. Click **New Project**, choose a name (e.g., `job-tracker`) and a region close to your Vercel deployment.
3. From the Neon dashboard, click **Connect** and copy the **Connection string** (it starts with `postgresql://...`).
4. Paste it as `DATABASE_URL` in your `.env` (for testing Neon locally) and in your Vercel environment variables.
5. On first request, `app.py` runs `db.create_all()` automatically and creates the `applications` table in Neon.

---

## Deploy to Vercel (Step by Step)

### 1. Push your code to GitHub
Make sure `.env`, `venv/`, and `*.db` are **not** tracked by Git (`.gitignore` already excludes them), then push your repository to GitHub.

### 2. Import into Vercel
1. Log in to [vercel.com](https://vercel.com/) and click **Add New... -> Project**.
2. Import your GitHub repository.
3. Vercel automatically detects `app.py` (Python/Flask) and `requirements.txt`.

### 3. Add Environment Variables in Vercel
In **Project Settings -> Environment Variables**, add:

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | Your Neon PostgreSQL connection string (`postgresql://...`) |
| `EMAIL_ADDRESS` | Your Gmail address |
| `EMAIL_APP_PASSWORD` | Your 16-character Gmail App Password |
| `SECRET_KEY` | A long random string for Flask sessions |
| `CRON_SECRET` | A long random secret token for securing the cron endpoint |

Click **Deploy** (or redeploy after adding environment variables).

### 4. How the Daily Cron Works
`vercel.json` configures a daily cron job compatible with Vercel's free Hobby plan:

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "crons": [
    {
      "path": "/api/cron/send-reminders",
      "schedule": "30 3 * * *"
    }
  ]
}
```

- Once every day at **03:30 UTC (9:00 AM IST)**, Vercel sends a `GET` request to `/api/cron/send-reminders`.
- Vercel automatically includes the header `Authorization: Bearer <CRON_SECRET>`.
- `app.py` verifies that this header matches your `CRON_SECRET` environment variable (returning `401 Unauthorized` if it does not match) and calls `send_follow_up_reminders()` to send one summary email if any applications are due today or overdue.

### 5. How to Test the Cron Route Manually
You can test your deployed cron route using `curl`:

1. **Test unauthorized access (should return `401`):**
   ```bash
   curl -i https://your-app-name.vercel.app/api/cron/send-reminders
   ```

2. **Test authorized cron execution (should return `200` and JSON):**
   ```bash
   curl -i -H "Authorization: Bearer YOUR_CRON_SECRET" \
     https://your-app-name.vercel.app/api/cron/send-reminders
   ```
   Example JSON response:
   ```json
   {
     "ok": true,
     "reminders_sent": 2,
     "email_sent": true,
     "message": "Sent reminder email for 2 application(s)."
   }
   ```
