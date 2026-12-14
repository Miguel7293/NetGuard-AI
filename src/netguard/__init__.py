"""NetGuard AI - unsupervised anomaly detection for computer networks."""

__version__ = "1.0.0"

import os as _os

# joblib/loky cannot count physical cores on some Windows hosts (no wmic): avoid the warning.
_os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(_os.cpu_count() or 1))
