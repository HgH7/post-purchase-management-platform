import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.merchants import router as merchants_router
from app.api.routes.orders import router as orders_router
from app.api.routes.returns import router as returns_router
from app.api.routes.refunds import router as refunds_router
from app.api.routes.support import router as support_router
from app.api.routes.reports import router as reports_router


app = FastAPI(title="Post-Purchase Management Platform API")
allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1/auth")
app.include_router(merchants_router, prefix="/api/v1/merchants")
app.include_router(orders_router, prefix="/api/v1/orders")
app.include_router(returns_router, prefix="/api/v1/returns")
app.include_router(refunds_router, prefix="/api/v1/refunds")
app.include_router(support_router, prefix="/api/v1/support")
app.include_router(reports_router, prefix="/api/v1/reports")


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
