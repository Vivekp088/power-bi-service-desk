"""Run in the repository root after building the benchmark warehouse."""
from streamlit.testing.v1 import AppTest
from pathlib import Path

app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"dashboard.py"), default_timeout=30).run()
assert not app.exception, app.exception
metrics={m.label:m.value for m in app.metric}
assert metrics=={"Tickets":"600","Resolved":"545","Open workload":"55","SLA compliance":"77.2%"},metrics
app.sidebar.multiselect[0].set_value(["Devices"]).run()
assert not app.exception,app.exception
metrics={m.label:m.value for m in app.metric}
assert metrics=={"Tickets":"143","Resolved":"126","Open workload":"17","SLA compliance":"58.7%"},metrics
app.sidebar.multiselect[0].set_value([]).run()
assert not app.exception,app.exception
assert any("Select at least one" in x.value for x in app.info)
print("PASS: dashboard baseline, filtered KPI, empty selection")
