from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.users import init_users_db
from routers import signals, admin, demodulation, auth

init_users_db()

app = FastAPI(title="Interactive Communication App API")

# Add CORS Middleware to allow requests from the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(signals.router, prefix="/api/signals", tags=["Signals"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(demodulation.router, prefix="/api/demodulate", tags=["Demodulation"])

@app.get("/")
def read_root():
    return {"message": "Welcome to the Interactive Communication App API"}
