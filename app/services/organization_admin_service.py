
import pyodbc

from app.core.security import hash_password
from app.repositories.user_repository import UserRepository
from app.repositories.organization_repository import OrganizationRepository


class OrganizationNotFoundError(Exception):
    pass


class OrganizationInactiveError(Exception):
    pass


class UserAlreadyExistsError(Exception):
    pass


def create_organization_admin(
    organisation_id: int,
    admin_data: dict,
    connection,
) -> dict:
    """
    Create an Admin user and assign them to an organisation.
    """

    user_repository = UserRepository(connection)
    organization_repository = OrganizationRepository(connection)

    # 1. Verify that the organisation exists
    organization = organization_repository.get_by_id(organisation_id)

    if not organization:
        raise OrganizationNotFoundError(
            "Organisation does not exist."
        )

    # 2. Verify that the organisation is active
    if not organization["IsActive"]:
        raise OrganizationInactiveError(
            "Cannot create an Admin for an inactive organisation."
        )

    # 3. Normalize input
    full_name = admin_data["full_name"].strip()
    email = str(admin_data["email"]).strip().lower()
    phone = admin_data.get("phone")

    # 4. Check whether the email is already registered
    if user_repository.email_exists(email):
        raise UserAlreadyExistsError(
            "This email address is already registered."
        )

    # 5. Hash the password using Argon2
    hashed_password = hash_password(admin_data["password"])

    try:
        # 6. Create user and organisation membership
        created_user = user_repository.create_user_with_organisation_membership(
            full_name=full_name,
            email=email,
            password_hash=hashed_password,
            organisation_id=organisation_id,
            role_id=2,
            phone=phone,
        )

    except pyodbc.IntegrityError as exc:
        connection.rollback()

        # Handle duplicate email caused by concurrent requests
        if user_repository.email_exists(email):
            raise UserAlreadyExistsError(
                "This email address is already registered."
            ) from exc

        raise

    # 7. Return safe user details (never return password hash)
    return {
        "id": str(created_user["UserID"]),
        "full_name": created_user["FullName"],
        "email": created_user["Email"],
        "phone": created_user["Phone"],
        "role": "admin",
        "organisation_id": organisation_id,
        "is_active": bool(created_user["IsActive"]),
        "is_superadmin": bool(created_user["IsSuperAdmin"]),
        "created_at": created_user["CreatedAt"],
    }
