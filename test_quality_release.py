import json,sqlite3,tempfile,unittest,subprocess,shutil
from contextlib import closing
from pathlib import Path
from warehouse import ROOT,build_sqlite,read_rows,export_csv

class ExportAndProvenance(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);db=folder/"warehouse.sqlite";build_sqlite(ROOT/"tickets.csv",db)
            with closing(sqlite3.connect(db)) as conn:
                rows=conn.execute("SELECT ticket_id,month_key,queue_name,priority_code,status,hours,target_hours,reopened FROM ticket_detail ORDER BY ticket_id").fetchall()
                self.assertEqual(conn.execute("SELECT source_label FROM dataset_metadata").fetchone()[0],"matches synthetic benchmark")
            path=folder/"export.csv";path.write_bytes(export_csv(rows).encode("utf-8"))
            self.assertEqual(sorted(read_rows(path)),sorted(read_rows(ROOT/"tickets.csv")))
            if shutil.which("node"):
                script="const e=require('./site/engine.js');const r=e.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(e.metrics(r)))"
                m=json.loads(subprocess.check_output(["node","-e",script],input=path.read_text(),cwd=ROOT,encoding="utf-8"))
                self.assertEqual((m["tickets"],m["resolved"],m["within"]),(600,545,421))
            custom=folder/"custom.csv";custom.write_bytes(export_csv(rows[:1]).encode("utf-8"))
            new=folder/"custom.sqlite";build_sqlite(custom,new)
            with closing(sqlite3.connect(new)) as conn:
                self.assertEqual(conn.execute("SELECT source_label FROM dataset_metadata").fetchone()[0],"unverified import")
