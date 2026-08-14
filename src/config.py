import json


class Config:
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str
    JWT_EXPIRY_MIN: int
    PORT: int
    API_PREFIX: str
    MAX_WORKERS: int
    QUEUE_TIMEOUT_SEC: int
    USERS: dict

    def __init__(self):
        with open("config/service-wrapper.json", "r") as f:
            data = json.load(f)
        self.JWT_SECRET_KEY = data.get("JWT_SECRET_KEY", "secret123")
        self.JWT_ALGORITHM = data.get("JWT_ALGORITHM", "HS256")
        self.JWT_EXPIRY_MIN = data.get("JWT_EXPIRY_MIN", 9999)
        self.API_PREFIX = data.get("API_PREFIX", "/api/v1")
        self.MAX_WORKERS = data.get("MAX_WORKERS", 1 )
        self.PORT = data.get("PORT", 8000)
        self.QUEUE_TIMEOUT_SEC = data.get("QUEUE_TIMEOUT_SEC", 5000)
        self.USERS = data.get("USERS", {"admin": "secret123"})