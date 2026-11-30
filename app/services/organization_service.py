import pyodbc

from app.repositories.organization_repository import OrganizationRepository


class OrganizationAlreadyExistsError(Exception):
    """Raised when an organisation code is already registered."""


class OrganizationNotFoundError(Exception):
    """Raised when an organisation does not exist."""


def create_organization(
    organization_data: dict,
    connection,
) -> dict:
    """Create an organisation in Azure SQL."""

    repository = OrganizationRepository(connection)

    organisation_name = organization_data["organisation_name"].strip()
    organisation_code = organization_data["organisation_code"].strip().upper()

    if repository.get_by_code(organisation_code):
        raise OrganizationAlreadyExistsError(
            "Organisation code is already registered."
        )

    try:
        organization = repository.create_organization(
            organisation_name=organisation_name,
            organisation_code=organisation_code,
            email=organization_data.get("email"),
            phone=organization_data.get("phone"),
            address=organization_data.get("address"),
            city=organization_data.get("city"),
            state=organization_data.get("state"),
            country=organization_data.get("country", "India"),
        )

    except pyodbc.IntegrityError as exc:
        connection.rollback()

        if repository.get_by_code(organisation_code):
            raise OrganizationAlreadyExistsError(
                "Organisation code is already registered."
            ) from exc

        raise

    return {
        "organisation_id": organization["OrganisationID"],
        "organisation_name": organization["OrganisationName"],
        "organisation_code": organization["OrganisationCode"],
        "email": organization["Email"],
        "phone": organization["Phone"],
        "address": organization["Address"],
        "city": organization["City"],
        "state": organization["State"],
        "country": organization["Country"],
        "is_active": bool(organization["IsActive"]),
        "created_at": organization["CreatedAt"],
    }


def get_organization(
    organisation_id: int,
    connection,
) -> dict:
    """Retrieve an organisation by its ID."""

    repository = OrganizationRepository(connection)

    organization = repository.get_by_id(organisation_id)

    if not organization:
        raise OrganizationNotFoundError(
            "Organisation not found."
        )

    return {
        "organisation_id": organization["OrganisationID"],
        "organisation_name": organization["OrganisationName"],
        "organisation_code": organization["OrganisationCode"],
        "email": organization["Email"],
        "phone": organization["Phone"],
        "address": organization["Address"],
        "city": organization["City"],
        "state": organization["State"],
        "country": organization["Country"],
        "is_active": bool(organization["IsActive"]),
        "created_at": organization["CreatedAt"],
    }