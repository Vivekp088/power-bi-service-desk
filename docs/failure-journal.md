# Engineering failure journal

Initial analytics workflow [49458908966](https://github.com/Vivekp088/power-bi-service-desk/actions/runs/49458908966) failed four jobs. Windows temporary database cleanup failed with WinError 32 because sqlite3 connection context managers control transactions but do not close handles. Explicit closing now releases handles. SQLite analytical SQL failed near "open", and PostgreSQL returned EMPTY_QUERY: a semicolon in a comment broke naive statement splitting. The new runner removes whole-line comments before splitting this controlled SQL file. Streamlit AppTest resolved dashboard.py relative to tests/; the test now uses an absolute path. All fixes require a successful rerun before release.

The browser model independently reproduces KPI counts across 140 filter combinations against actual SQLite queries. Import accepts the exact eight-column unquoted schema only. Imported files remain local and their provenance is not authenticated. Power BI Desktop and Oracle runtime remain separate acceptance tasks.

## Browser mobile layout
The first v2 browser run [49464964289](https://github.com/Vivekp088/power-bi-service-desk/actions/runs/49464964289) passed the KPI filters, pagination, CSV export, missing denominator and import validation interactions, but failed the final 320px layout assertion. I constrained intrinsic grid/flex widths, made file input and bar-chart sizing responsive, and added overflow diagnostics. The correction requires a passing rerun.
