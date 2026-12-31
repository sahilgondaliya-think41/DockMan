"""Authentication contract owned by the Core module."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    id: UUID
    email: str


class AuthenticationPort(Protocol):
    def authenticate(self, token: str) -> AuthenticatedUser | None: ...
