from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from app.core.database import init_db
from app.api import auth, circles, pacts, verification, wallet, shorts, pact_join_requests, circle_join_requests

# Initialize database tables on startup
init_db()

app = FastAPI(
    title="CirclePact API",
    description="A social execution network for real-world commitments",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(auth.router)
app.include_router(circles.router)
app.include_router(pacts.router)
app.include_router(verification.router)
app.include_router(wallet.router)
app.include_router(shorts.router)
app.include_router(pact_join_requests.router)
app.include_router(circle_join_requests.router)

# Static uploads directory
uploads_dir = Path(__file__).resolve().parent.parent / 'uploads'
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount('/uploads', StaticFiles(directory=str(uploads_dir)), name='uploads')


@app.get("/")
def read_root():
    """Root endpoint."""
    return {
        "message": "Welcome to CirclePact API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
