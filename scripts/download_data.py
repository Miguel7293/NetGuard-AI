"""Download the UNSW-NB15 network flow records (Parquet, ~180 MB) into data/raw/.

Source: UNSW-NB15 (Moustafa & Slay, 2015), Network-Flows export mirrored on the
Hugging Face Hub (rdpahalavan/UNSW-NB15).
"""

import urllib.request

from netguard.config import load_params, path

URL = "https://huggingface.co/datasets/rdpahalavan/UNSW-NB15/resolve/main/Network-Flows/UNSW_Flow.parquet"

dst = path(load_params()["data"]["raw_file"])
dst.parent.mkdir(parents=True, exist_ok=True)
if dst.exists():
    print("already present:", dst)
else:
    print("downloading", URL)
    urllib.request.urlretrieve(URL, dst)
    print("saved to", dst, f"({dst.stat().st_size / 1e6:.0f} MB)")
