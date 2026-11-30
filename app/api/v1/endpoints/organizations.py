
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import (
    get_current_user,
    get_current_organisation_membership,
    require_superadmin,
    require_organisation_permission,
)
from app.db.dependencies import get_sql_db

from app.schemas.organization import (
    OrganizationCreate,
    OrganizationResponse,
    OrganizationAdminCreate,
)

from app.services.organization_service import (
    create_organization,
    get_organization,
    OrganizationAlreadyExistsError,
    OrganizationNotFoundError,
)

from app.services.organization_admin_service import (
    create_organization_admin,
    OrganizationNotFoundError as OrganizationAdminNotFoundError,
    OrganizationInactiveError,
    UserAlreadyExistsError,
)


router = APIRouter(tags=["Organizations"])


# --------------------------------------------------
# 1. CREATE ORGANISATION
# --------------------------------------------------

@router.post(
    "/",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_organization_endpoint(
    organization_data: OrganizationCreate,
    connection=Depends(get_sql_db),
    current_user: dict = Depends(require_superadmin),
):
    """Create a new organisation. Super Admin only."""

    try:
        return create_organization(
            organization_data.model_dump(),
            connection,
        )

    except OrganizationAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


# --------------------------------------------------
# 2. GET ORGANISATION BY ID
# --------------------------------------------------

@router.get(
    "/{organisation_id}",
    response_model=OrganizationResponse,
)
def get_organization_endpoint(
    organisation_id: int,
    organisation_user: dict = Depends(
        get_current_organisation_membership
    ),
    connection=Depends(get_sql_db),
):
    """Retrieve an organisation accessible to the current user."""

    try:
        return get_organization(
            organisation_id,
            connection,
        )

    except OrganizationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


# --------------------------------------------------
# 3. CREATE ORGANISATION ADMIN
# --------------------------------------------------

@router.post(
    "/{organisation_id}/admins",
    status_code=status.HTTP_201_CREATED,
)
def create_organization_admin_endpoint(
    organisation_id: int,
    admin_data: OrganizationAdminCreate,
    connection=Depends(get_sql_db),
    current_user: dict = Depends(require_superadmin),
):
    """Create an Admin user. Super Admin only."""

    try:
        return create_organization_admin(
            organisation_id=organisation_id,
            admin_data=admin_data.model_dump(),
            connection=connection,
        )

    except OrganizationAdminNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except OrganizationInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


# --------------------------------------------------
# 4. GET CURRENT USER'S ORGANISATION MEMBERSHIP
# --------------------------------------------------

@router.get(
    "/{organisation_id}/my-membership",
)
def get_my_organisation_membership_endpoint(
    organisation_user: dict = Depends(
        get_current_organisation_membership
    ),
):
    """Get the logged-in user's organisation and assigned role."""

    return {
        "user_id": organisation_user["id"],
        "full_name": organisation_user["full_name"],
        "email": organisation_user["email"],
        "organisation_id": organisation_user["organisation_id"],
        "organisation_name": organisation_user["organisation_name"],
        "role": organisation_user["organisation_role"],
        "membership_id": organisation_user["membership_id"],
        "is_superadmin": organisation_user["is_superadmin"],
        "is_active": organisation_user["is_active"],
    }


# --------------------------------------------------
# 5. TEST CREATE FARMS PERMISSION
# --------------------------------------------------

@router.get(
    "/{organisation_id}/permission-test/create-farms",
)
def test_create_farms_permission(
    organisation_user: dict = Depends(
        require_organisation_permission("Create Farms")
    ),
):
    """Temporary endpoint to test the Create Farms permission."""

    return {
        "message": "Permission granted.",
        "permission": "Create Farms",
        "user": organisation_user["full_name"],
        "organisation": organisation_user["organisation_name"],
        "role": organisation_user["organisation_role"],
    }


# --------------------------------------------------
# 6. TEST MANAGE ORGANISATIONS PERMISSION
# --------------------------------------------------

@router.get(
    "/{organisation_id}/permission-test/manage-organisations",
)
def test_manage_organisations_permission(
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Organisations")
    ),
):
    """Temporary endpoint to test the Manage Organisations permission."""

    return {
        "message": "Permission granted.",
        "permission": "Manage Organisations",
        "user": organisation_user["full_name"],
        "organisation": organisation_user["organisation_name"],
        "role": organisation_user["organisation_role"],
    }
