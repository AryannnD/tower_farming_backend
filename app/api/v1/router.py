
from fastapi import APIRouter

from app.api.v1.endpoints import auth, organizations, farms, towers, tower_groups


api_router = APIRouter()


# --------------------------------------------------
# AUTHENTICATION ROUTES
# --------------------------------------------------

api_router.include_router(
    auth.router,
    prefix="/auth",
)


# --------------------------------------------------
# ORGANISATION ROUTES
# --------------------------------------------------

api_router.include_router(
    organizations.router,
    prefix="/organizations",
)


# --------------------------------------------------
# FARM ROUTES
# --------------------------------------------------

api_router.include_router(
    farms.router,
    prefix="/farms",
)


# --------------------------------------------------
# TOWER ROUTES
# --------------------------------------------------

api_router.include_router(
    towers.router,
    prefix="/towers",
)

# --------------------------------------------------
# TOWER GROUP ROUTES
# --------------------------------------------------

api_router.include_router(
    tower_groups.router,
    prefix="/tower-groups",
)