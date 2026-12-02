import csv
import subprocess
import sys

import pytest

pytestmark = pytest.mark.req("RF02")


def test_generator(tmp_path):
    subprocess.run([sys.executable, "scripts/generate_synthetic.py", "--out", str(tmp_path)], check=True)
    def rd(n):
        with open(tmp_path / n, encoding="utf-8") as f:
            return list(csv.DictReader(f))

    assert len(rd("children.csv")) == 200 and len(rd("educators.csv")) == 30
    att = rd("attendance.csv")
    assert len(att) >= 500  # umbral del OE3
    assert all(float(a["hours"]) > 0 for a in att)
