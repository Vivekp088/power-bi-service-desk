import json,subprocess,shutil,unittest,tempfile,sqlite3
from contextlib import closing
from pathlib import Path
from warehouse import ROOT,build_sqlite
@unittest.skipUnless(shutil.which("node"),"Node required")
class BrowserMetrics(unittest.TestCase):
    def test_parity(self):
        script="require('./site/data.js');const e=require('./site/engine.js');const r=e.parse(SERVICE_DESK_CSV);const fs=require('node:fs');const original=e.parse(fs.readFileSync('tickets.csv','utf8'));if(JSON.stringify(r)!==JSON.stringify(original))throw Error('Source mismatch');const f=[];for(const queue of ['all','Devices','Applications','Connectivity','Identity'])for(const priority of ['all','P1','P2','P3'])for(const month of ['all','2026-01','2026-02','2026-03','2026-04','2026-05','2026-06']){const filter={queue,priority,month};f.push({filter,m:e.metrics(e.filter(r,filter))});}console.log(JSON.stringify(f));"
        cases=json.loads(subprocess.check_output(["node","-e",script],cwd=ROOT,encoding="utf-8"))
        self.assertEqual(len(cases),140)
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"test.sqlite";build_sqlite(ROOT/"tickets.csv",db)
            with closing(sqlite3.connect(db)) as c:
                for case in cases:
                    f=case["filter"];where=[];params=[]
                    for k,col in (("queue","queue_name"),("priority","priority_code"),("month","month_key")):
                        if f[k]!="all":where.append(col+"=?");params.append(f[k])
                    q="SELECT COUNT(*),COUNT(hours),COALESCE(SUM(within_target),0),AVG(hours),SUM(reopened) FROM ticket_detail"
                    if where:q+=" WHERE "+" AND ".join(where)
                    n,r,w,avg,reopen=c.execute(q,params).fetchone();m=case["m"]
                    self.assertEqual([m["tickets"],m["resolved"],m["open"],m["within"],m["misses"]],[n,r,n-r,w,r-w])
                    for actual,expected in ((m["sla"],100*w/r if r else None),(m["reopened"],100*reopen/r if r else None),(m["avg"],avg)):
                        if expected is None:self.assertIsNone(actual)
                        else:self.assertAlmostEqual(actual,expected)

    def test_packaged_holdout(self):
        from analysis_pack import evaluate, extract
        rows = extract(ROOT / "site" / "files" / "warehouse.sqlite")
        self.assertEqual(len(rows), 600)
        self.assertEqual(evaluate(rows), [
            ("Baseline", "2026-06", 479, 66, 6.6515),
            ("priority_code", "2026-06", 479, 66, 5.2879),
            ("queue_name", "2026-06", 479, 66, 6.7727),
            ("priority_code+queue_name", "2026-06", 479, 66, 5.3561),
        ])
