from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import require_authenticated_user
from app.dependencies import (
    get_inventory_repository,
    get_product_catalog,
    get_purchase_order_repository,
    get_supplier_catalog,
)
from app.dev_auth import DevelopmentAuthenticationAdapter, create_dev_auth_router
from modules.inventory.api import create_router as create_inventory_router
from modules.purchase_orders.api import create_router
from shared.config import settings

app = FastAPI(title=settings.app_name, version="0.1.0")
app.state.app_env = settings.app_env
app.state.authentication_port = None
app.state.dev_auth_adapter = None
if settings.app_env == "development" and settings.dev_auth_token:
    dev_auth_adapter = DevelopmentAuthenticationAdapter(settings.dev_auth_token)
    app.state.authentication_port = dev_auth_adapter
    app.state.dev_auth_adapter = dev_auth_adapter
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(
    create_router(
        get_purchase_order_repository,
        get_supplier_catalog,
        get_product_catalog,
        require_authenticated_user,
    )
)
app.include_router(
    create_inventory_router(
        get_inventory_repository,
        get_product_catalog,
        require_authenticated_user,
    )
)
app.include_router(create_dev_auth_router())


@app.get(
    "/api/health",
    tags=["health"],
    summary="Check API health",
    description="Confirms the API process is responding.",
    response_description="API process is available",
)
def health_check() -> dict[str, str]:
    return {"status": "ok"}
