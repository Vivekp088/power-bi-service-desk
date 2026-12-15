"""Prepare a Kaggle dataset upload folder; does not publish."""
import argparse
import json
import shutil
from pathlib import Path
from warehouse import ROOT,read_rows
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("directory")
p.add_argument("--username",required=True)
a=p.parse_args()
import re
if not re.fullmatch(r"[A-Za-z0-9_-]+",a.username):
    p.error("Invalid Kaggle username")
read_rows(ROOT/"tickets.csv")
dest=Path(a.directory)
dest.mkdir(parents=True,exist_ok=False)
for name in ("tickets.csv","benchmark.csv"):
    shutil.copyfile(ROOT/name,dest/name)
metadata=json.loads((ROOT/"data/dataset-metadata.json").read_text())
metadata["id"]=a.username+"/synthetic-service-desk-sla-benchmark"
(dest/"dataset-metadata.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
shutil.copyfile(ROOT/"data/README.md",dest/"README.md")
print("Upload folder prepared. Review licensing and publish manually only if authorized.")
