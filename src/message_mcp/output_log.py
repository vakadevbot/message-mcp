"""Capture process output without changing the bytes of the MCP transport."""

from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
from threading import Lock, Thread
from typing import BinaryIO


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def run_logged(command: list[str], log_dir: Path | None = None) -> int:
    """Forward stdin directly; tee stdout and stderr into one file per run.

    Capturing pipes also covers binary writes, native libraries and inherited
    output from subprocesses. No log headers are added to either output stream.
    """
    directory = log_dir if log_dir is not None else PROJECT_ROOT / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    path = directory / f"message-mcp-{stamp}-{os.getpid()}.txt"
    lock = Lock()
    failures: list[Exception] = []

    with path.open("xb", buffering=0) as log:
        process = subprocess.Popen(
            command,
            stdin=sys.stdin,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"},
        )

        def copy(source: BinaryIO, destination: BinaryIO) -> None:
            try:
                with source:
                    while chunk := source.read1(65536):
                        with lock:
                            log.write(chunk)
                        destination.write(chunk)
                        destination.flush()
            except Exception as exc:
                failures.append(exc)
                # Stop instead of silently running without a working log/transport.
                process.terminate()

        threads = [
            Thread(target=copy, args=(process.stdout, sys.stdout.buffer)),
            Thread(target=copy, args=(process.stderr, sys.stderr.buffer)),
        ]
        for thread in threads:
            thread.start()
        try:
            result = process.wait()
        except KeyboardInterrupt:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            result = 130
        finally:
            for thread in threads:
                thread.join()
        if failures:
            raise RuntimeError("Cannot write MCP output to log or output stream") from failures[0]
        return result
