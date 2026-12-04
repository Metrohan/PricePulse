from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.admin.channels import router as admin_channels_router
from .api.admin.invitations import router as admin_invitations_router
from .api.auth import router as auth_router
from .api.internal.telegram import router as internal_telegram_router
from .api.matches import router as matches_router
from .api.me import router as me_router
from .api.products import router as products_router
from .core.config import settings

app = FastAPI(
    title="PricePulse API",
    version="0.1.0",
    docs_url=None if settings.app_env == "production" else "/docs",
    redoc_url=None if settings.app_env == "production" else "/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(admin_channels_router)
app.include_router(admin_invitations_router)
app.include_router(products_router)
app.include_router(matches_router)
app.include_router(me_router)
app.include_router(internal_telegram_router)


@app.get("/healthz")
async def health() -> dict:
    return {"status": "ok"}
