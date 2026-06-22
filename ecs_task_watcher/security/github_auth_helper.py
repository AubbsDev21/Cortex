import os
import json
import secrets
import boto3
import httpx
import asyncio
import jwt
 
from datetime import datetime, timedelta, timezone
from authlib.integrations.httpx_client import AsyncOAuth2Client
from botocore.exceptions import ClientError
from github import Github, Auth, GithubException
from fastapi import HTTPException
from ecs_task_watcher.core.logger import Logger
 
_logger = Logger("github_auth_helper")
 
def _load_github_secrets() -> dict:
    secret_name = os.getenv("GITHUB_SECRET_NAME", "dev/github-oauth")
    region = os.getenv("AWS_REGION", "us-east-1")
    try:
        client = boto3.session.Session().client("secretsmanager", region_name=region)
        response = client.get_secret_value(SecretId=secret_name)
        _logger.info("GitHub OAuth secrets loaded", secret=secret_name)
        return json.loads(response["SecretString"])
    except ClientError as e:
        _logger.error("Failed to load GitHub OAuth secrets", error=str(e))
        raise RuntimeError(f"Could not load GitHub secrets from Secrets Manager: {e}")
 
_secrets = _load_github_secrets()
 
GITHUB_CLIENT_ID: str = _secrets["GITHUB_CLIENT_ID"]
GITHUB_CLIENT_SECRET: str = _secrets["GITHUB_CLIENT_SECRET"]
GITHUB_ORG: str = _secrets.get("GITHUB_ORG", "")
GITHUB_REPO: str = _secrets.get("GITHUB_REPO", "Cortex")
GITHUB_REPO_OWNER: str = ""  # derived at startup by validate_github_config()

 
def _load_jwt_secret() -> str:
    secret_name = os.getenv("JWT_SECRET_NAME", "dev/jwt-key")
    region = os.getenv("AWS_REGION", "us-east-1")
    try:
        client = boto3.session.Session().client("secretsmanager", region_name=region)
        response = client.get_secret_value(SecretId=secret_name)
        _logger.info("JWT secret loaded", secret=secret_name)
        return json.loads(response["SecretString"])["JWT_SECRET_KEY"]
    except ClientError as e:
        _logger.error("Failed to load JWT secret", error=str(e))
        raise RuntimeError(f"Could not load JWT secret from Secrets Manager: {e}")
 
JWT_SECRET_KEY: str = _load_jwt_secret()
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
 
# Per OAuth RFC 8252, use 127.0.0.1 not localhost for loopback redirect URIs
CALLBACK_URI = os.getenv("GITHUB_CALLBACK_URI", "http://127.0.0.1:8000/auth/github/callback")
 
# Endpoint where the user is sent to Githubs authorization page, with query parameters:
# (values below are illustrative only — not real credentials)
# https://github.com/login/oauth/authorize
#   ?client_id=Iv1.a1b2c3d4e5f6g7h8
#   &redirect_uri=http://127.0.0.1:8000/auth/callback
#   &scope=read:org user:email
#   &state=xK9mP2qR7nL4vT8wY3uJ6cA1dZ5sE0fB
#   &code_challenge=E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM
#   &code_challenge_method=S256
#   &allow_signup=false
GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
# The URL to exchange the authorization code for an access token, with query parameters:
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
# The URL to get the authenticated user's info, with the access token in the Authorization header:
GITHUB_USER_URL = "https://api.github.com/user"
# GitHub device flow endpoints
GITHUB_DEVICE_CODE_URL = "https://github.com/login/device/code"
GITHUB_APP_URL = f"https://api.github.com/applications/{GITHUB_CLIENT_ID}"



 
# Access tokens expires after 10 minutes
STATE_EXPIRATION_SECONDS = 600
# Scopes: read:org to check org membership, user:email to get the user's email address
GITHUB_SCOPES = "read:org user:email"
# "Organization" or "User" — drives the authorization decision tree
_APP_OWNER_TYPE: str = ""
_APP_OWNER_LOGIN: str = ""


# -----------------------------------------------------------------------------
# Startup validation
# Calls the GitHub API to find out who owns the OAuth app.
# -----------------------------------------------------------------------------

async def validate_github_config() -> None:
    """
    Ask GitHub what type GITHUB_ORG actually is, then cache the result.
    Sets GITHUB_REPO_OWNER if the account resolves to a User.
    """
    global _APP_OWNER_TYPE, _APP_OWNER_LOGIN, GITHUB_REPO_OWNER

    if not GITHUB_ORG:
        raise RuntimeError("GITHUB_ORG must be set in secrets.")

    _logger.info("Checking GitHub OAuth app ownership...............")

    async with httpx.AsyncClient() as client:
        r = await client.get(
            f"https://api.github.com/users/{GITHUB_ORG}",
            headers={"Accept": "application/vnd.github+json"},
        )
        r.raise_for_status()

    _APP_OWNER_TYPE  = r.json()["type"]  # "Organization" or "User"
    _APP_OWNER_LOGIN = GITHUB_ORG

    if _APP_OWNER_TYPE == "User":
        GITHUB_REPO_OWNER = GITHUB_ORG

    _logger.info("GitHub OAuth app ownership confirmed", owner=_APP_OWNER_LOGIN, type=_APP_OWNER_TYPE)
 


 
 
# -----------------------------------------------------------------------------
# Building the Github OAuth url
# Authlib is used here only for building the authorization URL and generating
# the PKCE pair. Nothing else in the callback uses Authlib.
# -----------------------------------------------------------------------------
 
def build_oauth_url() -> AsyncOAuth2Client:
    return AsyncOAuth2Client(
        client_id=GITHUB_CLIENT_ID,
        client_secret=GITHUB_CLIENT_SECRET,
        redirect_uri=CALLBACK_URI,
        scope=GITHUB_SCOPES,
        code_challenge_method="S256",   # PKCE — strongly recommended by GitHub docs
    )
 
# -----------------------------------------------------------------------------
# Step 1: Build github auth url
# Authlib generates state + PKCE challenge automatically.
# code_verifier is returned so it can be stored in the session —
# it is needed in step 2 to prove ownership of the PKCE challenge.
# -----------------------------------------------------------------------------
 
async def get_github_auth_url(client: AsyncOAuth2Client) -> tuple[str, str, str]:
    # Generate PKCE code verifier — must be saved to session and sent in step 2
    code_verifier = secrets.token_urlsafe(96)
    url, state = client.create_authorization_url(
        GITHUB_AUTHORIZE_URL,
        code_verifier=code_verifier,
        allow_signup="false",  # Blocks new user signups on GitHub
    )
    return url, state, code_verifier
 
# -----------------------------------------------------------------------------
# Step 2: Exchange Github code for access token
# Uses plain httpx — no need to rebuild the Authlib client in the callback.
# The code and code_verifier are already available from the session.
# -----------------------------------------------------------------------------
 
async def exchange_code_for_token(code: str, code_verifier: str) -> str:
    """Exchange the one-time GitHub code for an access token.
 
    Args:
        code:          One-time code from GitHub's callback query params.
        code_verifier: PKCE verifier stored in session during step 1.
 
    Returns:
        GitHub access token string.
 
    Raises:
        HTTPException(400): If GitHub rejects the code or PKCE verification fails.
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            GITHUB_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id":     GITHUB_CLIENT_ID,
                "client_secret": GITHUB_CLIENT_SECRET,
                "code":          code,
                "redirect_uri":  CALLBACK_URI,
                "code_verifier": code_verifier,  # PKCE proof — proves we started this flow
            },
        )
 
    data = response.json()
 
    if "error" in data:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to exchange code for token: {data.get('error_description', data['error'])}",
        )
 
    return data["access_token"]
 
# -----------------------------------------------------------------------------
# Step 3: Fetch user profile & check if user is in org
# Uses plain httpx — straightforward GET requests with Authorization header.
# -----------------------------------------------------------------------------
 
async def fetch_github_user(access_token: str) -> dict:
    """Fetch the authenticated user's GitHub profile.
 
    Args:
        access_token: GitHub access token from exchange_code_for_token().
 
    Returns:
        GitHub user dict: id, login, email, name, avatar_url.
 
    Raises:
        HTTPException(401): If the token is invalid or revoked.
    """
    try:
        def _get_user():
            g = Github(auth=Auth.Token(access_token))
            user = g.get_user()
            return {
                "id":         user.id,
                "login":      user.login,
                "email":      user.email,
                "name":       user.name,
                "avatar_url": user.avatar_url,
            }
 
        return await asyncio.to_thread(_get_user)
 
    except GithubException as e:
        raise HTTPException(status_code=401, detail=f"Could not fetch GitHub user profile: {e.data}")
 
 
async def check_org_membership(access_token: str, username: str) -> bool:
    """Check if a user is a member of the required GitHub org.
 
    This is the authorization gate — a valid GitHub account is not
    enough. The user must also belong to GITHUB_ORG.
 
    Args:
        access_token: GitHub access token.
        username:     GitHub login to check.
 
    Returns:
        True if the user is an org member, False otherwise.
 
    Raises:
        HTTPException(403): If the org is private and membership cannot be verified.
        HTTPException(502): If GitHub returns an unexpected response.
    """
    try:
        def _check():
            g = Github(auth=Auth.Token(access_token))
            org = g.get_organization(_APP_OWNER_LOGIN)
            user = g.get_user(username)
            return org.has_in_members(user)
 
        return await asyncio.to_thread(_check)
 
    except GithubException as e:
        if e.status == 403:
            raise HTTPException(status_code=403, detail="Organization is private — cannot verify membership")
        raise HTTPException(status_code=502, detail=f"Could not check org membership: {e.data}")
    
        
async def check_repo_collaborator(access_token: str, username: str) -> bool:
    """
      Checking if user is a collaborator on the configured repo.
      Returns True if collaborator, False if not.
    """
    if not GITHUB_REPO:
        raise HTTPException(
            status_code=500,
            detail="GITHUB_REPO is not set. Add it to your secrets."
        )
 
    try:
        def _check():
            g = Github(auth=Auth.Token(access_token))
            repo = g.get_repo(f"{_APP_OWNER_LOGIN}/{GITHUB_REPO}")
            user = g.get_user(username)
            return repo.has_in_collaborators(user)
 
        return await asyncio.to_thread(_check)
 
    except GithubException as e:
        raise HTTPException(status_code=502, detail=f"Could not check repo collaborator: {e.data}")
    

async def is_authorized(access_token: str, username: str) -> bool:
    """
    Decision tree:
      1. Org-owned app  → org membership check → allow / deny
      2. User-owned app → is the user the account owner? → allow
      3.               → is the user a repo collaborator? → allow / deny
    """
    if _APP_OWNER_TYPE == "Organization":
        _logger.info("Checking org membership", org=_APP_OWNER_LOGIN, username=username)
        return await check_org_membership(access_token, username)

    if username.lower() == _APP_OWNER_LOGIN.lower():
        _logger.info("User is the app owner", username=username)
        return True

    _logger.info("Checking repo collaborator access", username=username)
    return await check_repo_collaborator(access_token, username)

 
# -----------------------------------------------------------------------------
# Step 4: Generate JWT token for our system after successful auth
# -----------------------------------------------------------------------------
 
def create_cortex_jwt(user: dict) -> str:
 
    timestamp = datetime.now(timezone.utc)
    payload = {
        "sub":          str(user["id"]),
        "github_login": str(user["login"]),
        "github_email": str(user["email"]) if user.get("email") else None,
        "github_org":   str(GITHUB_ORG),
        "iat":          timestamp,
        "exp":          timestamp + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
 
def verify_cortex_jwt(token: str) -> dict:
 
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

# -----------------------------------------------------------------------------
# Device flow for headless environments (Codespaces, SSH, OpenStack, etc.)
# The cli needs to poll for the token we generate here.
# -----------------------------------------------------------------------------

async def request_device_code() -> dict:
    """Request a device code from GitHub for the Device Authorization Flow.
       
       Called by GET /auth/device. Returns the user_code and verification_uri

       Returns:
        Dict with user_code, verification_uri, device_code, expires_in, interval.
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            GITHUB_DEVICE_CODE_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": GITHUB_CLIENT_ID,
                "scope": GITHUB_SCOPES,
            },
        )

        data = response.json()

        if "error" in data:
            raise HTTPException(
            status_code=502,
            detail=f"GitHub device code request failed: {data.get('error_description', data['error'])}",
        )

        return {
            "device_code":      data["device_code"],
            "user_code":        data["user_code"],
            "verification_uri": data["verification_uri"],
            "expires_in":       data.get("expires_in", 900),
            "interval":         data.get("interval", 5),
        }
    
# -----------------------------------------------------------------------------
# Polling for GitHub token in device flow access token
# -----------------------------------------------------------------------------
async def poll_device_token(device_code: str) -> dict:
   """Poll GitHub for the device flow access token.
      Endpoint: /auth/device/poll
      Args:
        device_code: The device_code returned by request_device_code().
        

    Returns:
        Dict with status and optionally access_token + github_login.

        User hasn't approved yet — keep polling:
            {"status": "pending"}

        Polling too fast — increase interval, keep polling:
            {"status": "slow_down"}

        User approved — contains Cortex JWT and GitHub username:
            {
                "status":       "approved",
                "access_token": "<access_token>...",
                "github_login": "John Doe"
            }

        Device code expired — user must run `cortex login` again:
            {"status": "expired"}

        User cancelled on GitHub:
            {"status": "denied"}
   """
   async with httpx.AsyncClient() as client:
        response = await client.post(
            GITHUB_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id":   GITHUB_CLIENT_ID,
                "device_code": device_code,
                "grant_type":  "urn:ietf:params:oauth:grant-type:device_code",
            },
        )
   data = response.json()
   
   match data.get("error"):
        case None:
            # approved fetch user profile, check org, issue Cortex JWT
            access_token = data["access_token"]
            user = await fetch_github_user(access_token)
            is_member = await is_authorized(access_token, user["login"])

            if not is_member:
                raise HTTPException(
                    status_code=403,
                    detail="Access denied. You are not authorized to access this app.",
                )
 
            cortex_token = create_cortex_jwt(user)
            return {
                "status":       "approved",
                "access_token": cortex_token,
                "github_login": user["login"],
            }
 
        case "authorization_pending":
            return {"status": "pending"}
 
        case "slow_down":
            return {"status": "slow_down"}
 
        case "expired_token":
            return {"status": "expired"}
 
        case "access_denied":
            return {"status": "denied"}
 
        case _:
            raise HTTPException(
                status_code=502,
                detail=f"Unexpected GitHub device flow error: {data.get('error')}",
            )
 