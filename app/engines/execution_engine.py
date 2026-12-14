import subprocess
import time
import sys
import os
import json


def execute_code(file_path):

    if not os.path.isfile(file_path):
        return {
            "status": "error",
            "exception_type": "FileNotFoundError",
            "message": "Python file does not exist"
        }

    start_time = time.time()

    try:

        result = subprocess.run(
            [sys.executable, file_path],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=os.path.dirname(os.path.abspath(file_path)) or None
        )

        end_time = time.time()

        execution_time = end_time - start_time

        stdout = result.stdout
        stderr = result.stderr

        if result.returncode == 0:
            status = "success"
        else:
            status = "failed"

    except subprocess.TimeoutExpired:

        status = "timeout"
        stderr = "Execution exceeded 5 seconds"
        stdout = ""

        execution_time = 5

    except Exception as e:

        status = "error"
        stderr = str(e)
        stdout = ""

        execution_time = 0

    lines = stderr.splitlines()

    if status == "failed" and lines:
        exception_type = lines[-1].split(":")[0]
    elif status == "timeout":
        exception_type = "TimeoutExpired"
    elif status == "error":
        exception_type = "ExecutionError"
    else:
        exception_type = None

    return {
    "status": status,
    "stdout": stdout.splitlines()[0],
    "stderr": stderr,
    "exception_type": exception_type,
    "execution_time": round(execution_time, 4)
   }