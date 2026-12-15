import csv
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from warehouse import ROOT,build_sqlite,read_rows,populate
from verify_database import verify
from dba import copy_database,health
from run_queries import analysis_statements

class WarehouseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir=Path(self.tmp.name)
        self.db=self.dir/"warehouse.sqlite"
        build_sqlite(ROOT/"tickets.csv",self.db)
    def test_benchmark(self):
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(verify(db)["All"][:4],(600,545,55,421))
            self.assertEqual(health(db),600)
    def test_duplicate_load_rolls_back(self):
        with closing(sqlite3.connect(self.db)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                populate(db,read_rows(ROOT/"tickets.csv"))
            self.assertEqual(health(db),600)
    def test_constraints(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            for vals in [(9999,"2026-01",99,"P1","Resolved",2,0),(9999,"2026-01",1,"P1","Open",2,0)]:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO ticket_fact VALUES (?,?,?,?,?,?,?)",vals)
    def test_backup_restore(self):
        backup=self.dir/"backup.sqlite"
        restored=self.dir/"restored.sqlite"
        self.assertEqual(copy_database(self.db,backup),600)
        self.assertEqual(copy_database(backup,restored),600)
        with closing(sqlite3.connect(restored)) as db: verify(db)
        with self.assertRaises(FileExistsError): copy_database(self.db,backup)
    def test_invalid_input(self):
        with (ROOT/"tickets.csv").open(newline="") as f: rows=list(csv.reader(f))
        rows[2][0]=rows[1][0]
        src=self.dir/"bad.csv"
        with src.open("w",newline="") as f: csv.writer(f).writerows(rows)
        with self.assertRaises(ValueError): build_sqlite(src,self.dir/"invalid.sqlite")
        self.assertFalse((self.dir/"invalid.sqlite").exists())
    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError): build_sqlite(ROOT/"tickets.csv",self.db)
    def test_analysis_queries(self):
        with closing(sqlite3.connect(self.db)) as db:
            for stmt in analysis_statements():
                if stmt.strip(): db.execute(stmt).fetchall()
