from fastapi import FastAPI

from app.config import settings
from app.handlers import register_handlers
from app.routers import auth, resources, system

app = FastAPI(title="Meeting Room Booking API", version="1.0.0")
app.state.settings = settings
register_handlers(app)
for router in (system.router, auth.router, resources.router):
    app.include_router(router, prefix="/api/v1")
