from contextlib import asynccontextmanager
from .pairing_routes import router as pairing_router

from fastapi import FastAPI

from .database import initialize_database
from .auth_routes import router as auth_router
from .session_routes import router as session_router
from .query_routes import router as query_router
from .admin_routes import router as admin_router
from .forgot_password_routes import router as forgot_password_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    yield


app = FastAPI(
    title="AI SQL Assistant Broker",
    description="Secure authentication and database connection service",
    version="1.0.0",
    lifespan=lifespan,
)


app.include_router(auth_router)
app.include_router(session_router)
app.include_router(pairing_router)
app.include_router(query_router)
app.include_router(admin_router)
app.include_router(forgot_password_router)


@app.get("/")
def home():

    return {"status": "running", "message": "AI SQL Assistant Broker is online."}


@app.get("/health")
def health():

    return {"status": "healthy"}
