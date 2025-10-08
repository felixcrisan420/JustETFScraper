import sys
import re
from pathlib import Path

class DualLogger:
    def __init__(self, log_path="data/runtime/runtime.log"):
        self.terminal = sys.__stdout__
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log = self.log_path.open("w", encoding="utf-8")
        self.ansi_escape = re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]')  # regex to strip ANSI codes

    def write(self, message):
        clean_message = self.ansi_escape.sub('', message)  # remove ANSI codes for log
        self.terminal.write(message)
        self.log.write(clean_message)

    def flush(self):
        self.terminal.flush()
        self.log.flush()


class ErrorLogger:
    def __init__(self, log_path="data/errors/errors.log"):
        self.path = Path(log_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.file = self.path.open("w", encoding="utf-8")

    def log(self, msg: str):
        self.file.write(msg + "\n")
        self.file.flush()

    def close(self):
        self.file.close()
