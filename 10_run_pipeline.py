import sys
import argparse
import subprocess

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

parser = argparse.ArgumentParser()

parser.add_argument(
    "--test",
    action="store_true"
)

parser.add_argument(
    "--days",
    type=int,
    default=7
)

args = parser.parse_args()


steps = [
    ["03_refresh_token.py"],
    ["08_fetch_metadata.py"],
    [
        "09_fetch_daily_stats.py",
        "--days",
        str(args.days)
    ]
]

if args.test:
    steps[-1].append("--test")


for step in steps:

    print("\n" + "=" * 60)
    print("RUNNING:", " ".join(step))
    print("=" * 60)

    subprocess.run(
        [sys.executable, *step],
        cwd=BASE_DIR,
        check=True
    )


print("\nPIPELINE COMPLETED SUCCESSFULLY")