import os
import sys
import time
import httpx
import typer
import webbrowser
 
from cortex_cli.core.logger import logger

def has_browser() -> bool:
    """
      Check if a usable browser is available on this machine.

      Checks two things:
        1. On Linux — DISPLAY or WAYLAND_DISPLAY must be set.
           A browser binary can exist but can't open a window without a display.
        2. webbrowser module can find a registered browser.

        Returns:
          True if a browser can be opened, False if headless environment.
    """

    if sys.platform.startswith("linux"):
        has_display = bool(
            os.environ.get("DISPLAY") or
            os.environ.get("WAYLAND_DISPLAY")
        )
        is_codespaces = os.environ.get("CODESPACES") == "true"
        if not has_display or is_codespaces:
            logger.debug("No display server found — headless environment detected")
            return False
        
    # Try to find defalut broswer
    try:
        webbrowser.get()
        return True
    except webbrowser.Error:
        logger.debug("No browser detected")
        return False
    

# ==========================================
# Web Flow
# ==========================================
def browser_login(base_url: str) -> str:
    """
    Authenticate via browser redirect to GitHub.

    Opens the browser to the backend /auth/login route.

    Args:
        base_url: Cortex backend base URL.

        Returns:
            Cortex JWT string.
    """
    login_uri = f"{base_url}/auth/login"
    # Opening Web browser to github login
    typer.echo("Opening browser to authenticate with Github......")
    webbrowser.open(login_uri)

    typer.echo("After approving on Github paste your access token below:")
    token = typer.prompt("Access token", hide_input=True)

    if not token:
        typer.echo("No token provided")
        raise typer.Exit(1)
    
    return token

# --------------------------------------------------
# Device Flow
# --------------------------------------------------

def device_login(base_url: str) -> str:
    """
       Authenticate via GitHub Device Flow — no browser needed.

       Asks the backend for a device code, shows the user a short code
       to enter at github.com/login/device.

       Args:
        base_url: Cortex backend base URL.

       Returns:
        Cortex JWT string.
    """
    # Ask the backend for a device code payload
    try:
        response = httpx.get(f"{base_url}/auth/device")
        response.raise_for_status()
    except httpx.RequestError as e:
        typer.echo(f"Could not reach the backend: {e}")
        raise typer.Exit(1)
    except httpx.HTTPStatusError as e:
        typer.echo(f"Backend error: {e.response.status_code}")
        raise typer.Exit(1)
    # Retirves values from that device flow paylaod
    data = response.json()
    user_code        = data["user_code"]
    verification_uri = data["verification_uri"]
    device_code      = data["device_code"]
    expires_in       = data.get("expires_in", 900)
    interval         = data.get("interval", 5)

    # show the user what to do
    typer.echo("")
    typer.echo("No browser detected — using GitHub Device Flow.")
    typer.echo("")
    typer.echo(f"  1. Open this URL on any device:  {verification_uri}")
    typer.echo(f"  2. Enter this code:              {user_code}")
    typer.echo("")
    typer.echo("Waiting for you to approve...")

    # Poll the backend until approved, expired, or denied is returned
    ttl = time.monotonic() + expires_in

    while time.monotonic() < ttl:
        time.sleep(interval)

        try:
            poll = httpx.get(
                f"{base_url}/auth/device/poll",
                params={"device_code": device_code},
            )
            poll.raise_for_status()
        except httpx.RequestError as e:
            typer.echo(f"Network error while polling: {e}")
            raise typer.Exit(1)
        except httpx.HTTPStatusError as e:
            typer.echo(f"Backend error while polling: {e.response.status_code}")
            raise typer.Exit(1)

        result = poll.json()

        match result.get("status"):
            case "approved":
                typer.echo("GitHub approved.")
                return result["access_token"]
            case "pending":
                # user hasn't approved yet — keep polling
                continue
            case "slow_down":
                # backend is telling us to back off
                interval += 5
                continue
            case "expired":
                typer.echo("Code expired. Run `cortex login` again.")
                raise typer.Exit(1)
            case "denied":
                typer.echo("Access denied. You cancelled the login.")
                raise typer.Exit(1)
            case _:
                typer.echo(f"Unexpected response from backend: {result}")
                raise typer.Exit(1)
            
    typer.echo("Code expired. Run `cortex login` again.")
    raise typer.Exit(1)
