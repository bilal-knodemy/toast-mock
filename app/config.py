from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    client_id: str = "mock-client-id"
    client_secret: str = "mock-client-secret"
    token_expires_in: int = 3600
    granted_scopes: str = "guest.pi:read,delivery_info.address:read"
    seed_order_count: int = 50
    seed_random_seed: int = 42

    model_config = {"env_file": ".env", "env_prefix": "TOAST_MOCK_"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
