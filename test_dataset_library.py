import csv,json,shutil,subprocess,tempfile,unittest,sqlite3
from pathlib import Path
from contextlib import closing
from warehouse import ROOT,build_sqlite
from prepare_uci import prepare,REQUIRED
class Library(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"),"Node required")
    def test_large_samples(self):
        for name,n in (("practice",5000),("large",20000)):
            script=f"const s=require('./site/samples.js'),e=require('./site/engine.js');let t=s.get('{name}');if(e.parse(t).length!=={n}||Buffer.byteLength(t)>2097152)throw Error('size');process.stdout.write(t)"
            text=subprocess.check_output(["node","-e",script],cwd=ROOT,encoding="utf-8")
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample.csv";p.write_text(text,encoding="utf-8");db=Path(d)/"sample.sqlite"
                self.assertEqual(build_sqlite(p,db),n)
                with closing(sqlite3.connect(db)) as c:self.assertEqual(c.execute("SELECT COUNT(*) FROM ticket_fact").fetchone()[0],n)
    def test_public_adapter(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"source.csv";out=Path(d)/"output.csv"
            row=dict(number="INC1",incident_state="Active",opened_at="01/01/2016 10:00",sys_updated_at="01/01/2016 10:05",resolved_at="?",priority="2 - High",made_sla="true",reassignment_count="0",reopen_count="0")
            with p.open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=sorted(REQUIRED));w.writeheader();w.writerow(row);w.writerow(dict(row,incident_state="Resolved",sys_updated_at="01/01/2016 12:00",resolved_at="01/01/2016 12:00",made_sla="false"))
            self.assertEqual(prepare(p,out)["incidents"],1)
            with out.open(newline="") as f:r=next(csv.DictReader(f))
            self.assertEqual((r["SourceSLAFlag"],r["ElapsedHours"],r["EventRows"]),("false","2.0","2"))
