from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import get_settings
from app.core.database import close_mongo_connection, connect_to_mongo, get_database
from app.routers import applications as applications_router
from app.routers import assistant as assistant_router
from app.routers import auth as auth_router
from app.routers import autofill as autofill_router
from app.routers import extension_api as extension_router
from app.routers import integrations as integrations_router
from app.routers import messages as messages_router
from app.routers import notifications as notifications_router
from app.routers import opportunities as opportunities_router
from app.routers import placement_inbox as placement_inbox_router
from app.routers import profile as profile_router
from app.routers import resumes as resumes_router

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        description="Smart Student Placement & Application Assistant Backend",
        version="1.0.0",
        docs_url=f"{settings.API_PREFIX}/docs",
        redoc_url=f"{settings.API_PREFIX}/redoc",
        openapi_url=f"{settings.API_PREFIX}/openapi.json",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # Allow web app and Chrome extensions
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=r"^chrome-extension://.*$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router.router, prefix=settings.API_PREFIX)
    app.include_router(profile_router.router, prefix=settings.API_PREFIX)
    app.include_router(resumes_router.router, prefix=settings.API_PREFIX)
    app.include_router(autofill_router.router, prefix=settings.API_PREFIX)
    app.include_router(opportunities_router.router, prefix=settings.API_PREFIX)
    app.include_router(messages_router.router, prefix=settings.API_PREFIX)
    app.include_router(assistant_router.router, prefix=settings.API_PREFIX)
    app.include_router(applications_router.router, prefix=settings.API_PREFIX)
    app.include_router(notifications_router.router, prefix=settings.API_PREFIX)
    app.include_router(integrations_router.router, prefix=settings.API_PREFIX)
    app.include_router(integrations_router.whatsapp_router, prefix=settings.API_PREFIX)
    app.include_router(placement_inbox_router.router, prefix=settings.API_PREFIX)
    app.include_router(extension_router.router, prefix=settings.API_PREFIX)

    @app.get(f"{settings.API_PREFIX}/health", tags=["System"])
    async def health_check():
        db = get_database()
        await db.command("ping")
        return {
            "status": "healthy",
            "app": settings.APP_NAME,
            "database": "connected",
            "ai_provider": settings.AI_PROVIDER,
        }

    return app


app = create_app()
