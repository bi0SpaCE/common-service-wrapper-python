from enum import Enum

from pydantic import BaseModel
from src.model.common import Message, ProgressReporter


class ExecutionState(str, Enum):
    INITIATED = "Initiated"
    RUNNING = "Running"
    COMPLETED = "Completed"
    FAILED = "Failed"


class OperationStatusResponse(BaseModel):
    messages: list[Message]
    executionState: str
    success: bool


class OperationResultResponse(BaseModel):
    executionState: str
    success: bool
    outputArguments: list[dict]
    messages: list[Message]


class OperationRecord:
    def __init__(self, handle_id: str, input_args: dict):
        self.handle_id = handle_id
        self.input_args = input_args
        self.state = ExecutionState.INITIATED
        self.success = True
        self.output_args: list[dict] = []
        self.reporter = ProgressReporter(handle_id)

    def fail(self, text: str, code: str = "UNHANDLED_EXCEPTION"):
        self.reporter.error(text, code)
        self.state = ExecutionState.FAILED
        self.success = False

    def complete(self, output_args: dict):
        if not self.is_terminal:
            self.state = ExecutionState.COMPLETED
            self.output_args = output_args
            self.success = True

    @property
    def is_terminal(self) -> bool:
        return self.state in (ExecutionState.COMPLETED, ExecutionState.FAILED)

    def as_status(self) -> OperationStatusResponse:
        return OperationStatusResponse(
            messages=self.reporter.messages,
            executionState=self.state,
            success=self.success,
        )

    def as_result(self) -> OperationResultResponse:
        return OperationResultResponse(
            executionState=self.state,
            success=self.success,
            outputArguments=self.output_args,
            messages=self.reporter.messages,
        )
