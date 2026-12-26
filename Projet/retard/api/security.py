"""Qui appelle (401), et a-t-il le droit (403) ?"""

import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException

from retard.config import get_settings


def _egal(recue: str, attendue: str | None) -> bool:
    # compare_digest : la durée de la comparaison ne trahit rien de la clé
    return bool(attendue) and secrets.compare_digest(recue.encode(), attendue.encode())


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    settings = get_settings()
    if not settings.api_key:
        raise HTTPException(500, "La clé API du serveur n'est pas configurée (.env)")
    if x_api_key and _egal(x_api_key, settings.admin_key):
        return "admin"
    if x_api_key and _egal(x_api_key, settings.api_key):
        return "agent"
    raise HTTPException(401, "Clé API absente ou invalide")


Role = Annotated[str, Depends(require_api_key)]


def require_admin(role: Role) -> str:
    if role != "admin":
        raise HTTPException(403, "Réservé à l'administrateur")
    return role
