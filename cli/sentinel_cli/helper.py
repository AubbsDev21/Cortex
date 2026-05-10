from rich.table import Table
from rich.panel import Panel

TRUNCATE_LIMIT = 110


def truncate(text: str) -> str:
    # cuts off text over limit and appends ... to hint theres more
    if len(text) > TRUNCATE_LIMIT:
        return text[:TRUNCATE_LIMIT] + "..."
    return text


def status_dot(status: str) -> str:
    # returns a colored dot based on incident status
    if status == "open":
        return "[green]●[/green]"
    return "[red]●[/red]"


def build_incidents_table(data: list) -> Table:
    # builds the rich table for the incidents command
    table = Table(show_header=True, header_style="bold", border_style="cyan")
    table.add_column("")
    table.add_column("ID")
    table.add_column("Service")
    table.add_column("Logs")
    table.add_column("AI Summary")
    table.add_column("Created")
    for i in data:
        table.add_row(
            status_dot(i["status"]),
            i["id"],
            i["service_name"],
            truncate(i["logs"]),
            truncate(i.get("bedrock_summary") or ""),
            i["created_at"]
        )
    return table


def build_incident_panel(i: dict) -> Panel:
    # builds the rich panel for the inspect command
    body = (
        f"Service:   {i['service_name']}\n"
        f"Status:    {i['status']}\n"
        f"Created:   {i['created_at']}\n"
        f"Resolved By: {i.get('resolved_by') or 'pending'}\n\n"
        f"Reason:    {i.get('failure_reason') or 'pending'}\n\n"
        f"[bold]Summary[/bold]\n{i.get('bedrock_summary', 'N/A')}"
    )
    return Panel(body, title=i["id"], border_style="cyan")
