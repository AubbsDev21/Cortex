import os
import httpx
import typer
from rich.console import Console
from cortex_cli.core.logger import logger, http_client, set_log_level
from cortex_cli.core.errors import APIError
from cortex_cli.helper import build_incidents_table, build_incident_panel
from cortex_cli import config as cfg
from cortex_cli.auth import has_browser, browser_login, device_login

console = Console()

###########################################################
# Locally testing
# export BASE_URL=http://localhost:8080
# AWS testing
# export BASE_URL=http://your-load-balancer-dns-name.us-east-1.elb.amazonaws.com
###########################################################
app = typer.Typer(
    name="cortex",
    help="Platform Cortex CLI — manage ECS incidents"
)


# runs before every command — initializes config file and sets log level
@app.callback()
def main(
    log_level: str = typer.Option("info", "--log-level", help="Log level: debug, info, none")
):
    cfg.init_config()
    set_log_level(log_level)


def _get_base_url() -> str:
    # env var takes precedence so CI/local overrides still work
    base_url = os.getenv("BASE_URL") or cfg.get_base_url()
    if not base_url:
        typer.echo("Error: base_url not set. Run `cortex configure` or set the BASE_URL env var.")
        raise typer.Exit(1)
    return base_url


# ============================================================================
# Configure
# ============================================================================
@app.command()
def configure(
    base_url: str = typer.Option(
        None,
        "--base-url",
        prompt="Base URL",
        prompt_required=True,
        help="Backend base URL e.g. http://localhost:8080"
    )
):
    """Set the backend base URL saved to ~/.cortex/config

    Example: cortex configure --base-url http://my-alb.us-east-1.elb.amazonaws.com
    """
    cfg.set_base_url(base_url)
    typer.echo(f"Config saved: base_url = {base_url}")


# ============================================================================
# Login
# ============================================================================
@app.command()
def login():
    """Log in to Cortex using your GitHub account.
 
    Automatically detects whether a browser is available.
    If yes — opens browser and redirects to GitHub (web flow).
    If no  — shows a code to enter at github.com/login/device (device flow).
             Works in Codespaces, SSH sessions, OpenStack, and any headless env.
 
    The token is saved to ~/.cortex/config after login.
 
    Example: cortex login
    """
    try:
        base_url = _get_base_url()

        if has_browser():
            # browser available — web redirect flow
            # backend handles all GitHub communication
            token = browser_login(base_url)
        else:
            # no browser — device flow
            # backend handles all GitHub communication
            token = device_login(base_url)

        # JWT stored in ~/.cortex/config — same for both flows
        cfg.set_token(token)
        typer.echo("Logged in successfully. Token saved to ~/.cortex/config")
        
 
        
    except typer.Exit:
        raise
    except httpx.RequestError as e:
        raise typer.Exit(1)
    except Exception as e:
        raise typer.Exit(1)


# ============================================================================
# Whoami
# ============================================================================
@app.command()
def whoami():
    """Show the currently logged in user.
 
    Reads the stored token and returns the GitHub identity
    associated with it.
 
    Example: cortex whoami
    """
    try:
        base_url = _get_base_url()
        token = cfg.get_token()
 
        if not token:
            typer.echo("Not logged in. Run `cortex login` first.")
            raise typer.Exit(1)
 
        response = http_client.get(
            f"{base_url}/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
 
        if response.status_code == 401:
            typer.echo("Token expired or invalid. Run `cortex login` again.")
            raise typer.Exit(1)
 
        data = response.json()
        typer.echo(f"Logged in as: {data.get('github_login')}")
        typer.echo(f"Email:        {data.get('github_email') or 'not set'}")
        typer.echo(f"Org:          {data.get('github_org')}")
 
    except typer.Exit:
        raise
    except httpx.HTTPStatusError as e:
        logger.error("http error fetching user", status=e.response.status_code, error=str(e))
        typer.echo(f"HTTP {e.response.status_code} error fetching user")
        raise typer.Exit(1)
    except httpx.RequestError as e:
        logger.error("connection error fetching user", error=str(e))
        typer.echo(f"Could not reach the backend: {e}")
        raise typer.Exit(1)
    except Exception as e:
        logger.error("unexpected error fetching user", error=str(e))
        typer.echo(f"Unexpected error: {e}")
        raise typer.Exit(1)
 

# ============================================================================
# Health
# ============================================================================
@app.command()
def health():
    """Check if the Platform Cortex service is healthy

    Example: cortex health
    """
    try:
        base_url = _get_base_url()
        response = http_client.get(f"{base_url}/health")
        typer.echo(response.json())
    except typer.Exit:
        raise
    # backend responded with a non-success status code
    except httpx.HTTPStatusError as e:
        logger.error("http error checking health", status=e.response.status_code, error=str(e))
        typer.echo(f"HTTP {e.response.status_code} error checking health")
        raise typer.Exit(1)
    # network level failure, dns, refused, timeout
    except httpx.RequestError as e:
        logger.error("connection error checking health", error=str(e))
        typer.echo(f"Could not reach the backend: {e}")
        raise typer.Exit(1)
    # catch-all for anything we didn't anticipate
    except Exception as e:
        logger.error("unexpected error checking health", error=str(e))
        typer.echo(f"Unexpected error: {e}")
        raise typer.Exit(1)


# ============================================================================
# Incidents
# ============================================================================
@app.command()
def incidents(
    status: str = typer.Option(None, help="Filter by status: open or resolved"),
    service_name: str = typer.Option(None, help="Filter by service name"),
    limit: int = typer.Option(9, help="Max number of incidents to return")
):
    """List all incidents

    Examples:
      cortex incidents
      cortex incidents --status open
      cortex incidents --service-name payment-service
      cortex incidents --status open --limit 10
    """
    try:
        base_url = _get_base_url()
        response = http_client.get(
            f"{base_url}/incidents",
            params={
                "status": status,
                "service_name": service_name,
                "limit": limit
            }
        )
        data = response.json()
        console.print(build_incidents_table(data))
    except typer.Exit:
        raise
    # backend responded with a non-success status code
    except httpx.HTTPStatusError as e:
        logger.error("http error fetching incidents", status=e.response.status_code, error=str(e))
        typer.echo(f"HTTP {e.response.status_code} error fetching incidents")
        raise typer.Exit(1)
    # network level failure, dns, refused, timeout
    except httpx.RequestError as e:
        logger.error("connection error fetching incidents", error=str(e))
        typer.echo(f"Could not reach the backend: {e}")
        raise typer.Exit(1)
    # catch-all for anything we didn't anticipate
    except Exception as e:
        logger.error("unexpected error fetching incidents", error=str(e))
        typer.echo(f"Unexpected error: {e}")
        raise typer.Exit(1)


# ============================================================================
# Inspect
# ============================================================================
@app.command()
def inspect(incident_id: str = typer.Argument(..., help="The incident ID to inspect")):
    """Get a single incident by ID

    Example: cortex inspect inc001
    """
    try:
        base_url = _get_base_url()
        response = http_client.get(f"{base_url}/incidents/{incident_id}")
        if response.status_code == 404:
            typer.echo(f"Incident {incident_id} not found")
            raise typer.Exit(1)
        console.print(build_incident_panel(response.json()))
    except typer.Exit:
        raise
    # backend responded with a non-success status code
    except httpx.HTTPStatusError as e:
        logger.error("http error fetching incident", incident_id=incident_id, status=e.response.status_code, error=str(e))
        typer.echo(f"HTTP {e.response.status_code} error fetching incident {incident_id}")
        raise typer.Exit(1)
    # network level failure, dns, refused, timeout
    except httpx.RequestError as e:
        logger.error("connection error fetching incident", incident_id=incident_id, error=str(e))
        typer.echo(f"Could not reach the backend: {e}")
        raise typer.Exit(1)
    # catch-all for anything we didn't anticipate
    except Exception as e:
        logger.error("unexpected error fetching incident", incident_id=incident_id, error=str(e))
        typer.echo(f"Unexpected error: {e}")
        raise typer.Exit(1)


# ============================================================================
# Resolve
# ============================================================================
@app.command()
def resolve(
    incident_id: str = typer.Argument(..., help="The incident ID to resolve"),
    failure_reason: str = typer.Option(..., prompt="Failure reason", help="What the reason for the failure"),
    resolved_by: str = typer.Option(..., prompt="Resolved by", help="Your name"),
    notes: str = typer.Option(None, help="What you did to fix it")
):
    """Resolve an incident

    Example: cortex resolve inc001 --failure-reason "OOM kill due to batch job exceeding heap limit" --resolved-by john.doe --notes "increased task memory to 2GB"
    """
    try:
        base_url = _get_base_url()
        response = http_client.post(
            f"{base_url}/incidents/{incident_id}/resolve",
            json={"failure_reason": failure_reason, "resolved_by": resolved_by, "notes": notes}
        )
        if response.status_code == 404:
            typer.echo(f"Incident {incident_id} not found")
            raise typer.Exit(1)
        if response.status_code == 409:
            typer.echo(f"Incident {incident_id} is already resolved")
            raise typer.Exit(1)
        # only confirm success if the backend actually returned 2xx
        if not response.is_success:
            typer.echo(f"Failed to resolve incident {incident_id}: {response.json()}")
            raise typer.Exit(1)
        typer.echo(f"Incident {incident_id} resolved successfully")
    except typer.Exit:
        raise
    # backend responded with a non-success status code
    except httpx.HTTPStatusError as e:
        logger.error("http error resolving incident", incident_id=incident_id, status=e.response.status_code, error=str(e))
        typer.echo(f"HTTP {e.response.status_code} error resolving incident {incident_id}")
        raise typer.Exit(1)
    # network level failure, dns, refused, timeout
    except httpx.RequestError as e:
        logger.error("connection error resolving incident", incident_id=incident_id, error=str(e))
        typer.echo(f"Could not reach the backend: {e}")
        raise typer.Exit(1)
    # catch-all for anything we didn't anticipate
    except Exception as e:
        logger.error("unexpected error resolving incident", incident_id=incident_id, error=str(e))
        typer.echo(f"Unexpected error: {e}")
        raise typer.Exit(1)


# ============================================================================
# Trigger
# ============================================================================
@app.command()
def trigger(
    task_arn: str = typer.Option(..., prompt="Task ARN", help="ECS task ARN"),
    group: str = typer.Option(..., prompt="Group", help="Service group e.g. service:payment-service"),
    reason: str = typer.Option("", help="Stopped reason"),
    logs: str = typer.Option("No logs available", prompt="Logs", help="Task logs")
):
    """Simulate an ECS task failure event

    Example: cortex trigger --task-arn arn:aws:ecs:us-east-1:123456789:task/payment-service/abc001 --group service:payment-service --reason "Essential container exited" --logs "FATAL: OutOfMemoryError"
    """
    try:
        base_url = _get_base_url()
        response = http_client.post(
            f"{base_url}/events/task-failure",
            json={
                "taskArn": task_arn,
                "group": group,
                "logs": logs,
                "lastStatus": "STOPPED"
            }
        )
        typer.echo(response.json())
    except typer.Exit:
        raise
    # backend responded with a non-success status code
    except httpx.HTTPStatusError as e:
        logger.error("http error triggering event", status=e.response.status_code, error=str(e))
        typer.echo(f"HTTP {e.response.status_code} error triggering event")
        raise typer.Exit(1)
    # network level failure, dns, refused, timeout
    except httpx.RequestError as e:
        logger.error("connection error triggering event", error=str(e))
        typer.echo(f"Could not reach the backend: {e}")
        raise typer.Exit(1)
    # catch-all for anything we didn't anticipate
    except Exception as e:
        logger.error("unexpected error triggering event", error=str(e))
        typer.echo(f"Unexpected error: {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
