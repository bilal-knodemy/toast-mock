import logging

from fastapi import FastAPI

from .auth.router import router as auth_router
from .orders.router import router as orders_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Mock Toast POS API",
        description="Simulates the Toast Orders API for tap-toast development and testing",
        version="1.0.0",
    )
    app.include_router(auth_router)
    app.include_router(orders_router)
    return app


app = create_app()
