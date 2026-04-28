from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from modules.auth.routes import router as auth_router


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    app = FastAPI(
        title="Attendance System API",
        description="Backend API for attendance system",
        version="1.0.0"
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    app.include_router(auth_router)
    
    return app

app = create_app()
