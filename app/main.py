import json

from engines.execution_engine import execute_code

import os

file_path = os.path.abspath("IntelliDebug/backend/tests/success.py")

result = execute_code(file_path)

print(json.dumps(result, indent=4))