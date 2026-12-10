# Gulmohar Hostel Management System

## AI chatbot setup (Groq)
The chatbot sends requests through Flask at `/api/chat`. The API key stays on the server in `.env` and is never sent to browser JavaScript.

1. Install Python 3.10+ and MySQL.
2. Open a terminal in this project folder.
3. Create and activate a virtual environment (optional but recommended):
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
4. Install packages: `pip install -r requirements.txt`
5. Check `.env`: add a valid Groq API key to `GROQ_API_KEY`; set `DB_PASSWORD` to your local MySQL root password.
6. In MySQL Workbench, open and execute `schema.sql`.
7. Start the app: `python app.py`
8. Open `http://127.0.0.1:5000`.

## Important security notes
- `.env` contains a private API credential. Do not share it, upload it to GitHub, or send it to anyone.
- The API key was pasted into a chat message. Treat it as exposed: revoke/rotate it in your Groq console and replace `GROQ_API_KEY` in `.env` with the new key before using the chatbot.
- `.env` is excluded by `.gitignore`. The `.env.example` file is safe to share.
- Set a strong unique `FLASK_SECRET_KEY` before deployment.
- `FLASK_DEBUG=true` is for local development only. Set it to `false` for deployment.
- This project still uses its existing frontend role/demo behavior; this change wires the AI chat to Groq and does not add production-grade authentication or authorization.
