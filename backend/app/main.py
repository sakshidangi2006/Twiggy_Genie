
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.restaurants import router as restaurant_router
from app.api.menus import router as menus_router
from app.api.carts import router as carts_router
from app.api.orders import router as orders_router
from app.api.eval import router as eval_router
from app.api.chat import router as chat_router
from app.api.profile import router as profile_router
from app.mcp.server import mcp

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration — register only once
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://twiggy-genie-kappa-three.vercel.app",
        "https://twiggy-genie-sakshidangi2006s-projects.vercel.app",
        "https://twiggy-genie-git-main-sakshidangi2006s-projects.vercel.app",
        "https://twiggy-genie-6lourpi9n-sakshidangi2006s-projects.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(restaurant_router, prefix="/api/v1")
app.include_router(menus_router, prefix="/api/v1")
app.include_router(carts_router, prefix="/api/v1")
app.include_router(orders_router, prefix="/api/v1")
app.include_router(eval_router)
app.include_router(chat_router)
app.include_router(profile_router, prefix="/api/v1")

app.mount(
    "/mcp",
    mcp.streamable_http_app(
        streamable_http_path="/",
        json_response=True
    )
)

@app.get("/")
def home():
    return {
        "message": "Welcome to the Twiggy Genie API!",
        "mcp_endpoint": "/mcp"
    }