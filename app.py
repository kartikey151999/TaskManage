from flask import Flask, jsonify, request, abort
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Task
from dateutil import parser as dateparser
from datetime import datetime
import os

DB_FILE = os.environ.get("TASKS_DB") or os.path.join(os.path.dirname(__file__), "tasks.db")
DATABASE_URL = f"sqlite:///{DB_FILE}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

app = Flask(__name__)


def init_db():
    if not os.path.exists(DB_FILE):
        Base.metadata.create_all(bind=engine)
    else:
        # Ensure tables exist
        Base.metadata.create_all(bind=engine)

# Ensure the database and tables exist when the module is imported.
init_db()


@app.route("/", methods=["GET"])
def index():
    return jsonify({"service": "Task API", "status": "ok"})


def parse_date(value):
    if value is None:
        return None
    try:
        return dateparser.parse(value)
    except Exception:
        return None


@app.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json() or {}
    title = data.get("title")
    if not title or not title.strip():
        return jsonify({"error": "title is required"}), 400

    description = data.get("description")
    status = data.get("status", "pending")
    priority = data.get("priority", 3)
    due_date_raw = data.get("due_date")
    due_date = parse_date(due_date_raw)
    if due_date_raw and due_date is None:
        return jsonify({"error": "invalid due_date format"}), 400

    try:
        priority = int(priority)
        if priority < 1 or priority > 5:
            raise ValueError()
    except Exception:
        return jsonify({"error": "priority must be integer between 1 and 5"}), 400

    task = Task(
        title=title.strip(),
        description=description,
        status=status if status in ("pending", "completed") else "pending",
        priority=priority,
        due_date=due_date,
    )
    session = SessionLocal()
    session.add(task)
    session.commit()
    session.refresh(task)
    result = task.to_dict()
    session.close()
    return jsonify(result), 201


@app.route("/tasks", methods=["GET"])
def list_tasks():
    session = SessionLocal()
    qs = session.query(Task)
    status = request.args.get("status")
    priority = request.args.get("priority")
    due_before = request.args.get("due_before")
    due_after = request.args.get("due_after")
    overdue = request.args.get("overdue")

    if status:
        qs = qs.filter(Task.status == status)
    if priority:
        try:
            p = int(priority)
            qs = qs.filter(Task.priority == p)
        except Exception:
            pass
    if due_before:
        d = parse_date(due_before)
        if d:
            qs = qs.filter(Task.due_date != None).filter(Task.due_date <= d)
    if due_after:
        d = parse_date(due_after)
        if d:
            qs = qs.filter(Task.due_date != None).filter(Task.due_date >= d)
    if overdue and overdue.lower() in ("1", "true", "yes"):
        now = datetime.utcnow()
        qs = qs.filter(Task.due_date != None).filter(Task.due_date < now).filter(Task.status != "completed")

    tasks = qs.order_by(Task.created_at.desc()).all()
    result = [t.to_dict() for t in tasks]
    session.close()
    return jsonify(result)


@app.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    session = SessionLocal()
    task = session.get(Task, task_id)
    if not task:
        session.close()
        return jsonify({"error": "not found"}), 404
    result = task.to_dict()
    session.close()
    return jsonify(result)


@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json() or {}
    session = SessionLocal()
    task = session.get(Task, task_id)
    if not task:
        session.close()
        return jsonify({"error": "not found"}), 404

    title = data.get("title")
    if title is not None:
        if not title.strip():
            session.close()
            return jsonify({"error": "title cannot be empty"}), 400
        task.title = title.strip()

    if "description" in data:
        task.description = data.get("description")

    if "status" in data:
        s = data.get("status")
        if s in ("pending", "completed"):
            task.status = s

    if "priority" in data:
        try:
            p = int(data.get("priority"))
            if p < 1 or p > 5:
                raise ValueError()
            task.priority = p
        except Exception:
            session.close()
            return jsonify({"error": "priority must be integer between 1 and 5"}), 400

    if "due_date" in data:
        dd = data.get("due_date")
        if dd is None or dd == "":
            task.due_date = None
        else:
            parsed = parse_date(dd)
            if parsed is None:
                session.close()
                return jsonify({"error": "invalid due_date format"}), 400
            task.due_date = parsed

    session.add(task)
    session.commit()
    session.refresh(task)
    result = task.to_dict()
    session.close()
    return jsonify(result)


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    session = SessionLocal()
    task = session.get(Task, task_id)
    if not task:
        session.close()
        return jsonify({"error": "not found"}), 404
    session.delete(task)
    session.commit()
    session.close()
    return jsonify({"status": "deleted"}), 200


@app.route("/tasks/<int:task_id>/complete", methods=["POST"])
def set_complete(task_id):
    data = request.get_json() or {}
    mark = data.get("completed")
    if mark is None:
        return jsonify({"error": "provide 'completed': true/false"}), 400
    session = SessionLocal()
    task = session.get(Task, task_id)
    if not task:
        session.close()
        return jsonify({"error": "not found"}), 404
    task.status = "completed" if bool(mark) else "pending"
    session.add(task)
    session.commit()
    session.refresh(task)
    result = task.to_dict()
    session.close()
    return jsonify(result)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
