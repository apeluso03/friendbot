import logging

import redis.asyncio as aioredis
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from config import cfg
from database import Base, engine
from routers import auth_router, billing_router, bot_router, examples_router

logging.basicConfig(
    level=getattr(logging, cfg.log_level, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="FriendBot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Rate limiting on auth endpoints (10 req/min per IP)
# ---------------------------------------------------------------------------

_redis: aioredis.Redis | None = None


@app.on_event("startup")
async def startup() -> None:
    global _redis
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    _redis = aioredis.from_url(cfg.redis_url, decode_responses=True)
    logger.info("FriendBot API started.")


@app.on_event("shutdown")
async def shutdown() -> None:
    if _redis:
        await _redis.aclose()


@app.middleware("http")
async def rate_limit_auth(request: Request, call_next):
    if _redis and request.url.path.startswith("/auth/"):
        ip = request.client.host if request.client else "unknown"
        key = f"ratelimit:auth:{ip}"
        count = await _redis.incr(key)
        if count == 1:
            await _redis.expire(key, 60)
        if count > 10:
            return Response(content='{"detail":"Too many requests. Try again later."}', status_code=429, media_type="application/json")
    return await call_next(request)


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth_router.router, prefix="/auth", tags=["auth"])
app.include_router(bot_router.router, prefix="/bot", tags=["bot"])
app.include_router(examples_router.router, prefix="/examples", tags=["examples"])
app.include_router(billing_router.router, prefix="/billing", tags=["billing"])


@app.get("/health")
async def health():
    return {"status": "ok"}
