
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.db.dependencies import get_sql_db
from app.repositories.user_repository import UserRepository
from app.repositories.organization_repository import OrganizationRepository


bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------
# AUTHENTICATE CURRENT USER
# --------------------------------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    connection=Depends(get_sql_db),
) -> dict:
    """Authenticate JWT and retrieve the current user from Azure SQL."""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized

    payload = decode_access_token(credentials.credentials)

    if not payload:
        raise unauthorized

    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        raise unauthorized

    repository = UserRepository(connection)
    user = repository.get_by_id(user_id)

    if not user or not user["IsActive"]:
        raise unauthorized

    is_superadmin = bool(user["IsSuperAdmin"])

    return {
        "id": str(user["UserID"]),
        "full_name": user["FullName"],
        "email": user["Email"],
        "phone": user["Phone"],
        "role": "superadmin" if is_superadmin else "viewer",
        "is_superadmin": is_superadmin,
        "is_active": bool(user["IsActive"]),
        "created_at": user["CreatedAt"],
    }


# --------------------------------------------------
# REQUIRE PLATFORM SUPER ADMIN
# --------------------------------------------------

def require_superadmin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Allow access only to the platform Super Admin."""

    if not current_user["is_superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform Super Admin privileges are required.",
        )

    return current_user


# --------------------------------------------------
# GET CURRENT USER'S ORGANISATION MEMBERSHIP
# --------------------------------------------------

def get_current_organisation_membership(
    organisation_id: int,
    current_user: dict = Depends(get_current_user),
    connection=Depends(get_sql_db),
) -> dict:
    """
    Retrieve the current user's active organisation membership.

    Super Admin can access any existing organisation.
    Other users must have an active membership.
    """

    organization_repository = OrganizationRepository(connection)
    organization = organization_repository.get_by_id(organisation_id)

    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found.",
        )

    if current_user["is_superadmin"]:
        return {
            **current_user,
            "organisation_id": organisation_id,
            "organisation_name": organization["OrganisationName"],
            "organisation_role": "superadmin",
            "membership_id": None,
        }

    user_repository = UserRepository(connection)

    membership = user_repository.get_organisation_membership(
        user_id=int(current_user["id"]),
        organisation_id=organisation_id,
    )

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have an active membership in this organisation.",
        )

    return {
        **current_user,
        "organisation_id": membership["OrganisationID"],
        "organisation_name": membership["OrganisationName"],
        "organisation_role": membership["RoleName"].lower(),
        "membership_id": membership["MembershipID"],
    }


# --------------------------------------------------
# REQUIRE A SPECIFIC ORGANISATION ROLE
# --------------------------------------------------

def require_organisation_role(*allowed_roles: str):
    """
    Restrict access based on the user's organisation role.

    Examples:
        Depends(require_organisation_role("admin"))
        Depends(require_organisation_role("admin", "farm_manager"))
    """

    normalized_roles = {
        role.strip().lower()
        for role in allowed_roles
    }

    def role_checker(
        organisation_user: dict = Depends(
            get_current_organisation_membership
        ),
    ) -> dict:

        if organisation_user["is_superadmin"]:
            return organisation_user

        user_role = organisation_user["organisation_role"]

        if normalized_roles and user_role not in normalized_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have the required role to perform this action.",
            )

        return organisation_user

    return role_checker


# --------------------------------------------------
# REQUIRE A SPECIFIC ORGANISATION PERMISSION
# --------------------------------------------------

def require_organisation_permission(*required_permissions: str):
    """
    Check whether the current user has the required
    permissions within the requested organisation.

    Examples:
        Depends(require_organisation_permission("Create Farms"))

        Depends(
            require_organisation_permission(
                "Create Farms",
                "Update Farms"
            )
        )

    Super Admin bypasses organisation-level permission checks.
    """

    normalized_permissions = {
        permission.strip().lower()
        for permission in required_permissions
    }

    def permission_checker(
        organisation_user: dict = Depends(
            get_current_organisation_membership
        ),
        connection=Depends(get_sql_db),
    ) -> dict:

        # Platform Super Admin has unrestricted access.
        if organisation_user["is_superadmin"]:
            return organisation_user

        repository = UserRepository(connection)

        user_permissions = repository.get_organisation_permissions(
            user_id=int(organisation_user["id"]),
            organisation_id=organisation_user["organisation_id"],
        )

        available_permissions = {
            permission.strip().lower()
            for permission in user_permissions
        }

        missing_permissions = (
            normalized_permissions - available_permissions
        )

        if missing_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have the required permission to perform this action.",
            )

        return {
            **organisation_user,
            "permissions": user_permissions,
        }

    return permission_checker
