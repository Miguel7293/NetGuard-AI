"""Simulate a network sensor delivering new raw flow logs to production.

Moves the next N batches from ``staging/`` to ``incoming/`` in the data container
(Azure Blob or local storage). The scheduled retraining workflow then ingests them.

Usage:
  python scripts/simulate_traffic.py --batches 2     # release two new hourly batches
  python scripts/simulate_traffic.py --status        # show released / pending batches
  python scripts/simulate_traffic.py --reset         # demo reset: empty incoming/ + manifest
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from netguard.storage import DATA_CONTAINER, Storage


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batches", type=int, default=1)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--reset", action="store_true")
    a = ap.parse_args()

    st = Storage()
    staging = [n for n in st.list(DATA_CONTAINER, "staging/") if n.endswith(".parquet")]
    released = {Path(n).name for n in st.list(DATA_CONTAINER, "incoming/")}

    if a.reset:
        if st.backend == "azure-blob":
            c = st._container(DATA_CONTAINER)
            for n in st.list(DATA_CONTAINER, "incoming/") + st.list(DATA_CONTAINER, "state/"):
                c.delete_blob(n)
        else:
            for n in st.list(DATA_CONTAINER, "incoming/") + st.list(DATA_CONTAINER, "state/"):
                (st.local_root / DATA_CONTAINER / n).unlink()
        print("incoming/ and manifest cleared")
        return

    pending = [n for n in staging if Path(n).name not in released]
    if a.status:
        print(f"[{st.backend}] released: {sorted(released)}")
        print(f"[{st.backend}] pending : {[Path(n).name for n in pending]}")
        return

    with tempfile.TemporaryDirectory() as tmp:
        for name in pending[: a.batches]:
            local = Path(tmp) / Path(name).name
            st.download(DATA_CONTAINER, name, local)
            st.upload(DATA_CONTAINER, f"incoming/{local.name}", local)
            print(f"released {local.name} -> incoming/")
    if not pending:
        print("no pending batches left (use --reset to restart the demo)")


if __name__ == "__main__":
    main()
