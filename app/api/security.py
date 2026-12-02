"""RF12: perfiles de acceso. Prueba de concepto con cabeceras X-User / X-Role
(la autenticación real con tokens queda fuera del alcance del anteproyecto).
En /docs aparece el botón "Authorize" para ingresarlas una sola vez."""
from typing import Annotated, NamedTuple

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

PERMS = {
    "admin": {"*"},
    "director": {"read", "children:w", "attendance:w", "staff:w", "billing:w", "payments:w", "export", "audit:r"},
    "educator": {"read", "attendance:w"},
    "accounting": {"read", "billing:w", "payments:w", "export"},
}

user_header = APIKeyHeader(name="X-User", auto_error=False, scheme_name="Usuario", description="Ej.: rosa")
role_header = APIKeyHeader(name="X-Role", auto_error=False, scheme_name="Rol",
                           description="admin, director, educator o accounting")


class Actor(NamedTuple):
    user: str
    role: str


def require(action: str):
    def dep(x_user: Annotated[str | None, Depends(user_header)] = None,
            x_role: Annotated[str | None, Depends(role_header)] = None) -> Actor:
        if not x_user or not x_role:
            raise HTTPException(401, "Faltan las cabeceras X-User y X-Role (use el botón Authorize en /docs)")
        perms = PERMS.get(x_role)
        if perms is None or ("*" not in perms and action not in perms):
            raise HTTPException(403, f"El rol '{x_role}' no puede ejecutar '{action}'")
        return Actor(x_user, x_role)
    return Depends(dep)
