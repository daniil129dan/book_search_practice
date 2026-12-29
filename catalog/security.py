from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
JWT_ISSUER = "book-search-practice"
TOKEN_TTL = timedelta(minutes=45)


def issue_token(user_id: int, secret: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "iss": JWT_ISSUER, "iat": now, "exp": now + TOKEN_TTL},
        secret,
        algorithm="HS256",
    )


def token_user_id(token: str, secret: str) -> int:
    claims = jwt.decode(
        token,
        secret,
        algorithms=["HS256"],
        issuer=JWT_ISSUER,
        options={"require": ["sub", "exp", "iat", "iss"]},
    )
    return int(claims["sub"])
