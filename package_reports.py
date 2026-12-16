"""Build portable BI files from the checked-in Power BI sources and analysis pack."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
import shutil
import csv

root = Path(__file__).resolve().parent
out = root / "site" / "files"

def tableau():
    wb = ET.Element("workbook", {"version":"18.1","original-version":"18.1", "source-build":"2023.1.0 (20231.23.0310.1044)", "xmlns:user":"http://www.tableausoftware.com/xml/user"})
    add = ET.SubElement
    ds = add(add(wb,"datasources"),"datasource",{"caption":"Service tickets","inline":"true","name":"desk","version":"18.1"})
    conn = add(ds,"connection",{"class":"textscan","directory":"Data","filename":"tableau.csv","separator":",","header":"yes","text-qualifier":'"',"charset":"UTF-8"})
    rel = add(conn,"relation",{"name":"tableau","table":"[tableau.csv]","type":"table"})
    columns = add(rel,"columns",{"header":"yes","outcome":"6"})
    fields = {}
    with (out/"tableau.csv").open(encoding="utf-8") as f:
        for idx,name in enumerate(next(csv.reader(f))):
            dim = name in ("queue_name","priority_code","month_key","status")
            kind = "string" if dim else "integer"
            add(columns,"column",{"datatype":kind,"name":name,"ordinal":str(idx)})
            attrs={"name":f"[{name}]","datatype":kind,"role":"dimension" if dim else "measure","type":"nominal" if dim else "quantitative"}
            fields[name]=attrs
            add(ds,"column",attrs)
    sheets=add(wb,"worksheets")
    for label,dim,metric,agg,mark in [
      ("Workload by queue","queue_name","ticket_id","Count","Bar"),
      ("Monthly intake","month_key","ticket_id","Count","Line"),
      ("Mean resolution hours","priority_code","hours","Avg","Bar")]:
        sheet=add(sheets,"worksheet",name=label)
        table=add(sheet,"table")
        view=add(table,"view")
        add(add(view,"datasources"),"datasource",name="desk",caption="Service tickets")
        deps=add(view,"datasource-dependencies",datasource="desk")
        for key in (dim,metric):
            add(deps,"column",fields[key])
        cat=f"[none:{dim}:nk]"
        val=f"[{'cnt' if agg=='Count' else 'avg'}:{metric}:qk]"
        for field,derivation,name,kind in [(dim,"None",cat,"nominal"),(metric,agg,val,"quantitative")]:
            add(deps,"column-instance",column=f"[{field}]",derivation=derivation,name=name,pivot="key",type=kind)
        add(view,"aggregation",value="true")
        add(table,"style")
        pane=add(add(table,"panes"),"pane",{"selection-relaxation-option":"selection-relaxation-allow"})
        add(add(pane,"view"),"breakdown",value="auto")
        add(pane,"mark",{"class":mark})
        add(table,"rows").text="[desk]."+(val if mark=="Line" else cat)
        add(table,"cols").text="[desk]."+(cat if mark=="Line" else val)
    windows=add(wb,"windows")
    for sheet in sheets:
        add(windows,"window",{"class":"worksheet","name":sheet.get("name")})
    ET.indent(wb)
    ET.ElementTree(wb).write(out/"ServiceDesk.twb",encoding="utf-8",xml_declaration=True)
    with ZipFile(out/"ServiceDesk.twbx","w",ZIP_DEFLATED) as z:
        z.write(out/"ServiceDesk.twb","ServiceDesk.twb")
        z.write(out/"tableau.csv","Data/tableau.csv")

if __name__=="__main__":
    out.mkdir(parents=True,exist_ok=True)
    for item in ['analysis/operations.xlsx','analysis/tableau.csv','tickets.csv','warehouse.sqlite','notebooks/03_resolution_model.ipynb']:
        shutil.copyfile(root/item,out/Path(item).name)
    with ZipFile(out/"PowerBI.zip","w",ZIP_DEFLATED) as z:
        for p in sorted(root.glob("ServiceDesk.*")):
            for f in sorted(p.rglob("*")) if p.is_dir() else [p]:
                if f.is_file() and ".pbi" not in f.parts:
                    z.write(f,f.relative_to(root))
    tableau()
