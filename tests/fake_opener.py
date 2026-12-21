"""Stand-in for the browser: records the arguments it was started with."""
import json
import os
import sys

with open(os.environ["OOY_TEST_OPENED"], "w", encoding="utf-8") as f:
    json.dump(sys.argv[1:], f)
