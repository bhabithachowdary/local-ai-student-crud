# Local AI-Powered Student Management CRUD API

A learning project built with **Python, FastAPI, SQLite, Ollama and (optionally) Linux systemd**.

## 1. Features

- Create, list, read, update and delete student records.
- SQLite persistence; data remains after the API restarts.
- Swagger UI at `http://127.0.0.1:8000/docs`.
- `POST /ask`: asks a local Ollama model a natural-language question using current student records as context.
- `GET /system/status`: reports backend and Ollama availability.
- Structured application logs suitable for `journalctl`.
- No paid AI API key is required.

**Important:** `/ask` is read-only. The LLM receives a snapshot of student data and cannot execute SQL or perform CRUD operations. Use the CRUD endpoints to change data.

## 2. Requirements

- Python 3.10 or newer (Python 3.11 recommended).
- Ollama installed locally: https://ollama.com/
- A model downloaded in Ollama. Example below uses `llama3.2:3b`.
- For the Linux service section: a Linux machine/VM with systemd.

## 3. Start on Windows (recommended first)

Open PowerShell in this project directory.

### Step A — Create and activate a virtual environment

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for this session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### Step B — Install Python packages

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step C — Install and start Ollama

Install Ollama from https://ollama.com/download.

In a terminal, download the model:

```powershell
ollama pull llama3.2:3b
```

Check the model is present:

```powershell
ollama list
```

Ollama normally runs as a background application on Windows. Confirm its local API responds:

```powershell
Invoke-RestMethod http://localhost:11434/api/tags
```

If you choose another model, set `OLLAMA_MODEL` to its exact name before starting FastAPI.

### Step D — Start FastAPI

In the activated virtual environment:

```powershell
$env:OLLAMA_URL = "http://127.0.0.1:11434"
$env:OLLAMA_MODEL = "llama3.2:3b"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Keep this terminal open. Open a browser at:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health: http://127.0.0.1:8000/health
- System status: http://127.0.0.1:8000/system/status

## 4. Test the APIs in Swagger

Open `/docs`. Expand each endpoint and select **Try it out**.

### Create a student — POST /students

```json
{
  "name": "Asha Rao",
  "age": 16,
  "class_name": "10A",
  "email": "asha.rao@example.com"
}
```

Expected: HTTP `201 Created`, with the generated student `id`.

Create two more records, for example:

```json
{
  "name": "Rahul Sharma",
  "age": 15,
  "class_name": "9B",
  "email": "rahul.sharma@example.com"
}
```

```json
{
  "name": "Meera Nair",
  "age": 17,
  "class_name": "12A",
  "email": "meera.nair@example.com"
}
```

### Read all students — GET /students

Expected: HTTP `200 OK` and a JSON array.

### Read one student — GET /students/{student_id}

Use an ID returned by the create operation.

### Update a student — PUT /students/{student_id}

Example request body:

```json
{
  "class_name": "11A",
  "age": 17
}
```

Only supplied fields are updated.

### Delete a student — DELETE /students/{student_id}

Use the student ID. A later GET for the same ID should return `404`.

### Ask the local AI — POST /ask

Example:

```json
{
  "question": "How many students are in the database and which class is Asha Rao in?"
}
```

Other questions to try:

- "List all students who are older than 15."
- "Who is in class 10A?"
- "Which student is the oldest?"
- "Do we have a student named Kiran?"

The answer is generated locally by Ollama using the database records supplied as context. Since LLMs can make mistakes, verify important answers against `GET /students`.

## 5. Test with curl (optional)

```bash
curl http://127.0.0.1:8000/health
```

Create:

```bash
curl -X POST http://127.0.0.1:8000/students \
  -H "Content-Type: application/json" \
  -d '{"name":"Asha Rao","age":16,"class_name":"10A","email":"asha.rao@example.com"}'
```

Ask:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"How many students are there?"}'
```

## 6. Run automated tests

Install dependencies (already done in Step B), then run:

```powershell
python -m pytest -q
```

The test uses a temporary SQLite database, so it does not modify your project database.

## 7. Linux systemd deployment

Do this after the application works locally. These steps assume Ubuntu/Debian or a similar systemd-based Linux distribution.

### Step A — Copy the project to Linux

Copy the project folder to the Linux machine, then:

```bash
sudo mkdir -p /opt/local-ai-student-crud
sudo cp -r local-ai-student-crud/. /opt/local-ai-student-crud/
sudo chown -R "$USER":"$USER" /opt/local-ai-student-crud
cd /opt/local-ai-student-crud
```

### Step B — Set up Python

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Step C — Install Ollama on Linux

Follow the official installation instructions at https://ollama.com/download/linux.

Then:

```bash
ollama pull llama3.2:3b
ollama list
```

Ensure the Ollama service is running:

```bash
systemctl status ollama
```

### Step D — Configure systemd

Edit `systemd/student-api.service`.

Replace `YOUR_LINUX_USERNAME` with the Linux account that owns the project. Confirm the project path and model name are correct.

Copy and enable the service:

```bash
sudo cp systemd/student-api.service /etc/systemd/system/student-api.service
sudo systemctl daemon-reload
sudo systemctl enable student-api
sudo systemctl start student-api
```

Check it:

```bash
sudo systemctl status student-api
```

### Step E — View logs

```bash
sudo journalctl -u student-api -f
```

Last 100 lines:

```bash
sudo journalctl -u student-api -n 100 --no-pager
```

Logs since today:

```bash
sudo journalctl -u student-api --since today
```

### Step F — Common service operations

```bash
sudo systemctl stop student-api
sudo systemctl restart student-api
sudo systemctl disable student-api
sudo systemctl enable student-api
```

The service currently binds to `127.0.0.1`, so it is accessible only from the Linux machine itself. For remote access, use a reverse proxy such as Nginx with authentication and HTTPS; do not expose an unauthenticated student-data API directly to the public internet.

## 8. Project structure

```text
local-ai-student-crud/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── schemas.py
│   ├── student_service.py
│   ├── ai_service.py
│   └── main.py
├── scripts/
│   └── run_windows.bat
├── systemd/
│   └── student-api.service
├── tests/
│   └── test_api.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 9. Troubleshooting

| Problem | What to check |
|---|---|
| `ollama` connection refused | Start Ollama and check port 11434 |
| Model not found | Run `ollama pull llama3.2:3b` |
| `ModuleNotFoundError` | Activate `.venv` and run `pip install -r requirements.txt` |
| Port 8000 already in use | Stop the other process or choose another port |
| Duplicate email | Each student email must be unique |
| Student not found | Confirm the ID using `GET /students` |
| systemd service fails | Run `journalctl -u student-api -n 100 --no-pager` and check paths/user in the unit file |

## 10. Suggested implementation order

1. Install Python and create the virtual environment.
2. Install dependencies.
3. Start FastAPI and confirm `/health`.
4. Open Swagger and test all five student CRUD routes.
5. Confirm that data persists after restarting FastAPI.
6. Install Ollama and pull the model.
7. Test `/system/status`.
8. Test `/ask` with real student records.
9. Run automated tests.
10. Deploy on Linux using systemd.
11. Verify automatic restart and inspect logs with journalctl.
12. Push the finished project to GitHub.

## 11. GitHub submission

Create a public or private repository named `local-ai-student-crud`.

```bash
git init
git add .
git commit -m "Build local AI-powered student CRUD API"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/local-ai-student-crud.git
git push -u origin main
```

Do not commit `.env`, database files containing real student data, passwords, or private information.

## 12. What you should be able to demonstrate

- A student being created through Swagger.
- The student appearing in the SQLite-backed GET response.
- A student record being updated.
- A student being deleted.
- Ollama answering a question about the current database records.
- The API running as a systemd service.
- Logs visible in journalctl.
- The service restarting after a failure.

That demonstrates the complete learning path: REST API development, database persistence, local AI integration, Linux service management and operational logging.
