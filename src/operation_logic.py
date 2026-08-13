import random
import time

from src.model.common import ProgressReporter


def execute_operation(
    input_arguments: dict, reporter: ProgressReporter
) -> dict | list[dict]:
    reporter.progress_status(f"Operation started with arguments: {input_arguments}")
    reporter.progress_percentage(0.123)
    time.sleep(9)
    reporter.progress_percentage(0.42)
    time.sleep(1)
    reporter.progress_status("Midway message")
    reporter.progress_percentage(0.5)
    # With a probability of 25%, raise an exception. This will fail the operation.
    if random.random() > 0.75:
        raise Exception("This is just a test")

    in1 = int(input_arguments["in1"])
    in2 = int(input_arguments["in2"])

    time.sleep(5)
    reporter.progress_status("Finished!!!")

    return {"result": in1 + in2}
