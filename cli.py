import click
import requests
from dateutil import parser as dateparser

DEFAULT_URL = "http://127.0.0.1:5000"


def format_task(t):
    due = t.get("due_date") or "-"
    return f"[{t['id']}] {t['title']} (status={t['status']}, priority={t['priority']}, due={due})"


@click.group()
@click.option("--url", default=DEFAULT_URL, show_default=True, help="API base URL")
@click.pass_context
def cli(ctx, url):
    ctx.ensure_object(dict)
    ctx.obj["url"] = url.rstrip("/")


@cli.command()
@click.option("--title", prompt=True)
@click.option("--description", default="")
@click.option("--priority", default=3, type=int, help="1 (highest) - 5 (lowest)")
@click.option("--due-date", default=None, help="ISO date string")
@click.pass_context
def create(ctx, title, description, priority, due_date):
    url = ctx.obj["url"] + "/tasks"
    payload = {"title": title, "description": description, "priority": priority}
    if due_date:
        payload["due_date"] = due_date
    r = requests.post(url, json=payload)
    if r.status_code == 201:
        click.echo("Task created:")
        click.echo(format_task(r.json()))
    else:
        click.echo("Error: " + r.text)


@cli.command(name="list")
@click.option("--status", default=None, help="Filter by status: pending/completed")
@click.option("--priority", default=None, type=int, help="Filter by priority")
@click.option("--overdue", is_flag=True, help="Show overdue tasks")
@click.pass_context
def _list(ctx, status, priority, overdue):
    url = ctx.obj["url"] + "/tasks"
    params = {}
    if status:
        params["status"] = status
    if priority:
        params["priority"] = priority
    if overdue:
        params["overdue"] = "true"
    r = requests.get(url, params=params)
    if r.status_code == 200:
        items = r.json()
        if not items:
            click.echo("No tasks found.")
            return
        for t in items:
            click.echo(format_task(t))
    else:
        click.echo("Error: " + r.text)


@cli.command()
@click.argument("task_id", type=int)
@click.pass_context
def get(ctx, task_id):
    url = f"{ctx.obj['url']}/tasks/{task_id}"
    r = requests.get(url)
    if r.status_code == 200:
        t = r.json()
        click.echo("Task details:")
        click.echo(format_task(t))
        click.echo("Description: " + (t.get("description") or "-"))
    else:
        click.echo("Error: " + r.text)


@cli.command()
@click.argument("task_id", type=int)
@click.option("--title", default=None)
@click.option("--description", default=None)
@click.option("--priority", default=None, type=int)
@click.option("--due-date", default=None)
@click.option("--status", default=None)
@click.pass_context
def update(ctx, task_id, title, description, priority, due_date, status):
    url = f"{ctx.obj['url']}/tasks/{task_id}"
    payload = {}
    if title is not None:
        payload["title"] = title
    if description is not None:
        payload["description"] = description
    if priority is not None:
        payload["priority"] = priority
    if due_date is not None:
        payload["due_date"] = due_date
    if status is not None:
        payload["status"] = status
    r = requests.put(url, json=payload)
    if r.status_code == 200:
        click.echo("Updated:")
        click.echo(format_task(r.json()))
    else:
        click.echo("Error: " + r.text)


@cli.command()
@click.argument("task_id", type=int)
@click.pass_context
def delete(ctx, task_id):
    url = f"{ctx.obj['url']}/tasks/{task_id}"
    r = requests.delete(url)
    if r.status_code == 200:
        click.echo("Deleted")
    else:
        click.echo("Error: " + r.text)


@cli.command()
@click.argument("task_id", type=int)
@click.option("--completed/--pending", default=True)
@click.pass_context
def complete(ctx, task_id, completed):
    url = f"{ctx.obj['url']}/tasks/{task_id}/complete"
    r = requests.post(url, json={"completed": completed})
    if r.status_code == 200:
        click.echo("Updated:")
        click.echo(format_task(r.json()))
    else:
        click.echo("Error: " + r.text)


if __name__ == "__main__":
    cli()
