import json


class Config:
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str
    JWT_EXPIRY_MIN: int
    API_PREFIX: str
    MAX_WORKERS: int
    QUEUE_TIMEOUT_SEC: int
    USERS: dict

    def __init__(self):
        with open("config.json", "r") as f:
            data = json.load(f)
        self.JWT_SECRET_KEY = data["JWT_SECRET_KEY"]
        self.JWT_ALGORITHM = data["JWT_ALGORITHM"]
        self.JWT_EXPIRY_MIN = data["JWT_EXPIRY_MIN"]
        self.API_PREFIX = data["API_PREFIX"]
        self.MAX_WORKERS = data["MAX_WORKERS"]
        self.QUEUE_TIMEOUT_SEC = data["QUEUE_TIMEOUT_SEC"]
        self.USERS = data["USERS"]