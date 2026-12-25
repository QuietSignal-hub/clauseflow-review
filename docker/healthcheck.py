"""Container health check: exit 0 when GET /api/health answers 200, otherwise exit 1.

Uses only the standard library because the slim image has no curl.
"""

import os
import sys
import urllib.request

PORT = os.environ.get("PORT", "8000")
URL = f"http://127.0.0.1:{PORT}/api/health"

try:
    with urllib.request.urlopen(URL, timeout=4) as response:
        sys.exit(0 if response.status == 200 else 1)
except Exception as exc:  # any failure (refused, timeout, 5xx) means unhealthy
    print(f"health check failed: {exc}", file=sys.stderr)
    sys.exit(1)
