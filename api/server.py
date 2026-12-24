# api/server.py
"""FastAPI-сервер AgentOS.

Запуск:  uvicorn api.server:app --host 0.0.0.0 --port 8000
"""

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.deps import check_auth, check_rate_limit
from api.routes import agents, data, status
from system import config

app = FastAPI(title="AgentOS API", version="0.2")

origins = [o.strip() for o in config.get(
    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:5500"
).split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

common = [Depends(check_auth), Depends(check_rate_limit)]
app.include_router(status.router, prefix="/status", dependencies=common)
app.include_router(agents.router, prefix="/agents", dependencies=common)
app.include_router(data.router, prefix="/data", dependencies=common)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Не протекаем внутренние детали наружу."""
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
