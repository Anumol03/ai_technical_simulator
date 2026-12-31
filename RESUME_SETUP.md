# Resume analyzer setup

From the project directory, install the dependencies and English model:

```powershell
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
python manage.py migrate
```

Start Django in one terminal:

```powershell
python manage.py runserver
```

Start Vite in another terminal:

```powershell
npm.cmd run dev
```

Open the Vite URL, create a new account and sign in. On Resume Analyzer, select a PDF or DOCX (maximum 5 MB), paste a job description, and select Analyze Resume. Vite forwards `/api` requests to Django on port 8000. Restart Vite after changing its configuration.

Accounts created by the earlier browser-only demo are separate from Django accounts; create a new account to use the API. The Django settings are for local development and need production configuration before deployment.
