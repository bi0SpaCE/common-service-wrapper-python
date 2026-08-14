from src.config import Config
import uvicorn
_config = Config()

if __name__ == "__main__":
    uvicorn.run("src.async_operation_api:app", host="0.0.0.0", port=_config.PORT, reload=True)