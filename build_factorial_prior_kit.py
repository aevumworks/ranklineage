"""Build a deterministic, dependency-free zipapp for the exact prior comparison."""
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED,ZipInfo
import argparse


def build(out):
    root=Path(__file__).resolve().parent
    entries={name:(root/name).read_bytes() for name in (
        "factorial_sensitivity.py","factorial_weighted.py","factorial_prior_compare.py")}
    entries["__main__.py"]=b"from factorial_prior_compare import main\nraise SystemExit(main())\n"
    with Path(out).open("xb") as f,ZipFile(f,"w") as z:
        for name,raw in sorted(entries.items()):
            i=ZipInfo(name,date_time=(1980,1,1,0,0,0));i.compress_type=ZIP_STORED;i.external_attr=0o100644<<16;i.create_system=3
            z.writestr(i,raw)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output");build(p.parse_args().output)
