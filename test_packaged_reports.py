"""Cross-check the downloads without requiring desktop BI software."""
import csv
import json
from pathlib import Path
import sqlite3
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
BUNDLE = BASE / "site" / "files"


class ReportChecks(unittest.TestCase):
    def test_warehouse_and_csv(self):
        with (BUNDLE / "tickets.csv").open(newline="") as f, (BASE / "tickets.csv").open(newline="") as raw:
            self.assertEqual(list(csv.reader(f)), list(csv.reader(raw)))
        with (BUNDLE / "tableau.csv").open(newline="") as f:
            records = list(csv.reader(f))
        db = sqlite3.connect((BUNDLE / "warehouse.sqlite").as_uri() + "?mode=ro", uri=True)
        try:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            rows = db.execute("SELECT * FROM ticket_detail ORDER BY ticket_id")
            self.assertEqual(records[0], [item[0] for item in rows.description])
            self.assertEqual(len(records), 601)
            self.assertEqual(records[1:], [["" if v is None else str(v) for v in row] for row in rows])
        finally:
            db.close()

    def test_powerbi(self):
        with ZipFile(BUNDLE / "PowerBI.zip") as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn("ServiceDesk.pbip", archive.namelist())
            self.assertEqual(sum(n.endswith("/visual.json") for n in archive.namelist()), 8)
            for name in archive.namelist():
                if name.endswith((".bim", ".json", ".pbip")):
                    self.assertEqual(json.loads(archive.read(name)), json.loads((BASE / name).read_bytes()))

    def test_tableau(self):
        with ZipFile(BUNDLE / "ServiceDesk.twbx") as archive:
            xml = ET.fromstring(archive.read("ServiceDesk.twb"))
            self.assertEqual(len(xml.findall("./worksheets/worksheet")), 3)
            connection = xml.find(".//connection")
            data = connection.get("directory") + "/" + connection.get("filename")
            self.assertEqual(archive.read(data).splitlines(), (BUNDLE / "tableau.csv").read_bytes().splitlines())

    def test_excel_and_notebook(self):
        with ZipFile(BUNDLE / "operations.xlsx") as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(len(ET.fromstring(archive.read("xl/worksheets/sheet3.xml")).findall(".//{*}row")), 601)
        book = "03_resolution_model.ipynb"
        self.assertEqual(json.loads((BUNDLE / book).read_bytes()), json.loads((BASE / "notebooks" / book).read_bytes()))
