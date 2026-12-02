"""Freeze the catalog split (DECISIONS 2026-12-03, "Catalog split and A6 on
the hand-authored catalog"): the 2026-11-24 split rule (`split()` in
a5_catalog.py, seed 0), applied unchanged to the distinct catalog families in
hand_families() order. Merged families follow the family they merged into.

  python experiments/a5_split.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from a5_catalog import SEED, split  # noqa: E402

from taxgap.config import results_dir  # noqa: E402
from taxgap.mutations.handmade import hand_families  # noqa: E402

CATALOG = ("a5c1", "a5c2", "a5c3")


def main() -> None:
    d = results_dir("a5")
    groups = json.load(open(d / ("+".join(CATALOG) + "_distinct.json")))["groups"]
    fams = hand_families()
    units = [fid for fid in fams if fid in groups]  # hand_families() order
    sp = split([{"id": fid, "mechanism": fams[fid].mechanism} for fid in units], SEED)
    sp["merged"] = {k: [x for x in v if x != k] for k, v in groups.items() if len(v) > 1}
    sp["mechanisms"] = {fid: fams[fid].mechanism for fid in units}
    sp["source"] = "+".join(CATALOG) + "_distinct.json"
    (d / "split.json").write_text(json.dumps(sp, indent=1))
    for k in ("test", "val", "train"):
        print(k, len(sp[k]), sp[k])
    print("test-only mechanisms:", sp["test_only_mechanisms"])


if __name__ == "__main__":
    main()
