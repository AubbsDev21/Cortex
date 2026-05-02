import os

import jwt


def handler(event, context):
    auth_header = event.get("headers", {}).get("authorization", "")
    if not auth_header.startswith("Bearer "):
        return {"isAuthorized": False}

    token = auth_header[7:]
    public_key = os.environ.get("JWT_PUBLIC_KEY", "")

    try:
        payload = jwt.decode(token, public_key, algorithms=["RS256"])
        return {
            "isAuthorized": True,
            "context": {
                "sub": payload.get("sub", ""),
                "email": payload.get("email", ""),
            },
        }
    except jwt.InvalidTokenError:
        return {"isAuthorized": False}
