# How to Host Your Disease Symptom Checker for Free

Since your application uses a **Python Flask Backend** and a Frontend, you need a host that supports Python. Here are the best free options:

## Option 1: Render (Recommended) 🚀
Render offers a free tier for Web Services that is easy to set up.

### Steps:
1.  **Push your code to GitHub**:
    *   Initialize git if you haven't: `git init`
    *   Add files: `git add .`
    *   Commit: `git commit -m "Initial commit"`
    *   Create a repo on GitHub and push.

2.  **Sign up at [render.com](https://render.com)**.

3.  **Create a New Web Service**:
    *   Connect your GitHub repository.
    *   **Runtime**: Python 3
    *   **Build Command**: `pip install -r requirements.txt`
    *   **Start Command**: `gunicorn app:app` (You may need to add `gunicorn` to your `requirements.txt`)

4.  **Environment Variables**:
    *   Add your Supabase URL:
        *   Key: `DATABASE_URL`
        *   Value: `postgresql://postgres:[YOUR_PASSWORD]@db.[YOUR_PROJECT].supabase.co:5432/postgres`
    *   Add `SECRET_KEY` (random string).

5.  **Deploy**: Click "Create Web Service".

**Note**: The free tier on Render spins down after 15 minutes of inactivity (takes ~30s to wake up).

---

## Option 2: PythonAnywhere 🐍
Great for Flask, but the free tier has some restrictions (no outgoing requests to non-whitelisted sites, but Supabase might work if configured properly or using their MySQL).

1.  Sign up at **[pythonanywhere.com](https://www.pythonanywhere.com)**.
2.  Go to **Web** tab -> **Add a new web app**.
3.  Select **Flask** -> **Python 3.10** (or similar).
4.  Upload your code (can use their online shell to `git clone`).
5.  Configure the **WSGI configuration file** to point to your `app.py`.
6.  Install dependencies: `pip install -r requirements.txt --user`.

---

## Important Pre-Deployment Checklist
1.  **`requirements.txt`**: Ensure this file lists ALL libraries (`flask`, `flask_sqlalchemy`, `gunicorn`, `psycopg2-binary`, etc.).
2.  **Database**:
    *   **Do NOT use SQLite** (`local.db`) on Render or temporary hosting, as your user data will be deleted every time the app restarts.
    *   **Use Supabase**: Ensure `app.py` is reading `os.environ.get('DATABASE_URL')` and that you strictly use the Supabase Postgres URL in production settings.

## Need to generate requirements.txt?
Run this in your terminal:
```bash
pip freeze > requirements.txt
```
