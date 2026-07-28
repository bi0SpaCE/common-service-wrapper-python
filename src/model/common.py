from datetime import datetime, timezone
from enum import Enum
import logging
import threading
import uuid

from pydantic import BaseModel, field_serializer

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)


class MessageType(str, Enum):
    INFO = "Info"
    WARNING = "Warning"
    ERROR = "Error"
    EXCEPTION = "Exception"


class Message(BaseModel):
    code: str = "GENERAL"
    correlationId: str = ""
    messageType: MessageType = MessageType.INFO
    text: str
    timestamp: datetime = None

    model_config = {"populate_by_name": True}

    def model_post_init(self, __context: None) -> None:
        if self.timestamp is None:
            object.__setattr__(self, "timestamp", datetime.now(timezone.utc))
        if not self.correlationId:
            object.__setattr__(self, "correlationId", str(uuid.uuid4()))

    @field_serializer("timestamp")
    def serialize_ts(self, ts: datetime, _info: None) -> str:
        return ts.isoformat()


class ProgressReporter:
    def __init__(self, handle_id: str):
        self._handle_id = handle_id
        self._messages: list[Message] = []
        self._lock = threading.Lock()

    def _emit(
        self, text: str, code: str, msg_type: MessageType, correlation_id: str = None
    ) -> None:
        log.info(f"Received {msg_type} from {self._handle_id}: [{code}] {text}")
        msg = Message(
            text=text,
            code=code,
            messageType=msg_type,
            correlationId=correlation_id or self._handle_id,
        )
        with self._lock:
            self._messages.append(msg)

    def info(self, text: str, code: str = "INFO") -> None:
        self._emit(text, code, MessageType.INFO)

    def progress_status(self, status: str, code: str = "progress_status") -> None:
        self._emit(
            status,
            code,
            MessageType.INFO,
            "progress_status",
        )

    def progress_percentage(
        self, percentage: float, code: str = "progress_percentage"
    ) -> None:
        self._emit(
            str(percentage),
            code,
            MessageType.INFO,
            "progress_percentage",
        )

    def warning(self, text: str, code: str = "WARNING") -> None:
        self._emit(text, code, MessageType.WARNING)

    def error(self, text: str, code: str = "ERROR") -> None:
        self._emit(text, code, MessageType.ERROR)

    def exception(self, text: str, code: str = "EXCEPTION") -> None:
        self._emit(text, code, MessageType.EXCEPTION)

    @property
    def messages(self) -> list["Message"]:
        with self._lock:
            return list(self._messages)
