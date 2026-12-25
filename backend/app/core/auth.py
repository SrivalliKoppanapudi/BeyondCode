from threading import Lock
from time import monotonic
from typing import Annotated, cast
from uuid import UUID

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import PyJWKClientError, PyJWTError
from starlette.exceptions import HTTPException

ALGORITHMS = ("ES256", "RS256")
bearer = HTTPBearer(auto_error=False)


def invalid_token() -> HTTPException:
    return HTTPException(401, headers={"WWW-Authenticate": "Bearer"})


class SupabaseAuth:
    def __init__(self, project_url: str) -> None:
        self.issuer = f"{project_url}/auth/v1"
        self.keys = jwt.PyJWKClient(
            f"{self.issuer}/.well-known/jwks.json",
            lifespan=300,
            timeout=2,
        )
        self._key_lock = Lock()
        self._refresh_after = 0.0
        self._retry_after = 0.0

    def _resolve_key(self, kid: str, algorithm: str) -> jwt.PyJWK:
        # Bound network refreshes when untrusted requests supply unknown key IDs.
        with self._key_lock:
            now = monotonic()
            if now < self._retry_after:
                raise HTTPException(503)
            try:
                cached = self.keys.get_signing_keys()
                key = next((item for item in cached if item.key_id == kid), None)
                if key is None and now >= self._refresh_after:
                    self._refresh_after = now + 15
                    key = next(
                        (
                            item
                            for item in self.keys.get_signing_keys(refresh=True)
                            if item.key_id == kid
                        ),
                        None,
                    )
            except PyJWKClientError, ValueError:
                self._retry_after = now + 5
                raise HTTPException(503) from None
        if key is None or key.algorithm_name != algorithm:
            raise invalid_token()
        return key

    def verify(self, token: str) -> UUID:
        if len(token) > 8192:
            raise invalid_token()
        try:
            header = jwt.get_unverified_header(token)
            algorithm, kid = header.get("alg"), header.get("kid")
            if not isinstance(algorithm, str) or algorithm not in ALGORITHMS:
                raise invalid_token()
            if not isinstance(kid, str) or not 1 <= len(kid) <= 128:
                raise invalid_token()
            key = self._resolve_key(kid, algorithm)
            claims = jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                issuer=self.issuer,
                audience="authenticated",
                options={"require": ["iss", "aud", "sub", "exp", "iat", "role"]},
            )
            subject = claims["sub"]
            if claims["role"] != "authenticated" or not isinstance(subject, str):
                raise invalid_token()
            owner = UUID(subject)
            if str(owner) != subject or not owner.int:
                raise invalid_token()
            return owner
        except PyJWTError, ValueError:
            raise invalid_token() from None


def require_owner(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UUID:
    if credentials is None:
        raise invalid_token()
    verifier = cast(SupabaseAuth | None, request.app.state.auth)
    if verifier is None:
        raise HTTPException(503)
    return verifier.verify(credentials.credentials)
