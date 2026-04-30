import os
import httpx
import typer

###########################################################
# Locally testing
# export BASE_URL=http://localhost:8080
# AWS testing
# export BASE_URL=http://your-load-balancer-dns-name.us-east-1.elb.amazonaws.com
###########################################################
app = typer.Typer(
    name="sentinel",
    help="Platform Sentinel CLI — manage ECS incidents"
)


def _get_base_url() -> str:
    base_url = os.getenv("BASE_URL")
    if not base_url:
        typer.echo("Error: BASE_URL environment variable not set")
        raise typer.Exit(1)
    return base_url


@app.command()
def health():
    """Check if the Platform Sentinel service is healthy"""
    try:
        base_url = _get_base_url()
        response = httpx.get(f"{base_url}/health")
        typer.echo(response.json())
    except typer.Exit:
        raise
    except Exception as e:
        typer.echo(f"Error checking health: {e}")
        raise typer.Exit(1)


@app.command()
def incidents(
    status: str = typer.Option(None, help="Filter by status: open or resolved"),
    service_name: str = typer.Option(None, help="Filter by service name"),
    limit: int = typer.Option(50, help="Max number of incidents to return")
):
    """List all incidents"""
    try:
        base_url = _get_base_url()
        response = httpx.get(
            f"{base_url}/incidents",
            params={
                "status": status,
                "service_name": service_name,
                "limit": limit
            }
        )
        typer.echo(response.json())
    except typer.Exit:
        raise
    except Exception as e:
        typer.echo(f"Error fetching incidents: {e}")
        raise typer.Exit(1)


@app.command()
def inspect(incident_id: str = typer.Argument(..., help="The incident ID to inspect")):
    """Get a single incident by ID"""
    try:
        base_url = _get_base_url()
        response = httpx.get(f"{base_url}/incidents/{incident_id}")
        if response.status_code == 404:
            typer.echo(f"Incident {incident_id} not found")
            raise typer.Exit(1)
        typer.echo(response.json())
    except typer.Exit:
        raise
    except Exception as e:
        typer.echo(f"Error fetching incident: {e}")
        raise typer.Exit(1)


@app.command()
def resolve(
    incident_id: str = typer.Argument(..., help="The incident ID to resolve"),
    resolved_by: str = typer.Option(..., help="Your name"),
    notes: str = typer.Option(None, help="What you did to fix it")
):
    """Resolve an incident"""
    try:
        base_url = _get_base_url()
        response = httpx.post(
            f"{base_url}/incidents/{incident_id}/resolve",
            json={"resolved_by": resolved_by, "notes": notes}
        )
        if response.status_code == 404:
            typer.echo(f"Incident {incident_id} not found")
            raise typer.Exit(1)
        if response.status_code == 409:
            typer.echo(f"Incident {incident_id} is already resolved")
            raise typer.Exit(1)
        typer.echo(f"Incident {incident_id} resolved successfully")
        typer.echo(response.json())
    except typer.Exit:
        raise
    except Exception as e:
        typer.echo(f"Error resolving incident: {e}")
        raise typer.Exit(1)


@app.command()
def trigger(
    task_arn: str = typer.Option(..., help="ECS task ARN"),
    group: str = typer.Option(..., help="Service group e.g. service:payment-service"),
    reason: str = typer.Option(..., help="Stopped reason"),
    logs: str = typer.Option("No logs available", help="Task logs")
):
    """Simulate an ECS task failure event"""
    try:
        base_url = _get_base_url()
        response = httpx.post(
            f"{base_url}/events/task-failure",
            json={
                "taskArn": task_arn,
                "group": group,
                "stoppedReason": reason,
                "logs": logs,
                "lastStatus": "STOPPED"
            }
        )
        typer.echo(response.json())
    except typer.Exit:
        raise
    except Exception as e:
        typer.echo(f"Error triggering event: {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()