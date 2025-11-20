# Task Management API with CLI

This project implements a simple Task Management REST API with a command-line client.

Requirements
- Python 3.8+
- Install dependencies: `pip install -r requirements.txt`

Quick start

1. Create and activate a virtual environment (optional but recommended):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Run the API server:

```powershell
python app.py
```

The server will start at `http://127.0.0.1:5000` and will create `tasks.db` automatically.

CLI usage

The CLI (`cli.py`) interacts with the API. Examples:

Create a task:

```powershell
python cli.py create --title "Buy milk" --description "2 liters" --priority 2 --due-date "2025-12-01"
```

List tasks:

```powershell
python cli.py list
python cli.py list --status pending
python cli.py list --overdue
```

Get task details:

```powershell
python cli.py get 1
```

Update a task:

```powershell
python cli.py update 1 --title "Buy almond milk" --priority 1
```

Mark complete/pending:

```powershell
python cli.py complete 1 --completed
python cli.py complete 1 --pending
```

Delete:

```powershell
python cli.py delete 1
```

API Endpoints

- `POST /tasks` - create task. JSON: `title` (required), `description`, `priority` (1-5), `due_date` (ISO string)
- `GET /tasks` - list tasks. Query params: `status`, `priority`, `due_before`, `due_after`, `overdue` (true)
- `GET /tasks/<id>` - get task
- `PUT /tasks/<id>` - update task fields
- `DELETE /tasks/<id>` - delete task
- `POST /tasks/<id>/complete` - set completion: JSON `{ "completed": true|false }`

Data model

Task fields: `id`, `title`, `description`, `status` (`pending` or `completed`), `priority` (1-5), `created_at`, `due_date`.

Assumptions
- Priority is an integer between 1 (highest) and 5 (lowest).
- `due_date` accepts ISO-formatted date/time strings parseable by `dateutil`.
- CLI communicates with the running API server; the server must be running for CLI commands to work.

Notes
- Follow PEP8 where practical; this is a minimal implementation suitable for further extension.
