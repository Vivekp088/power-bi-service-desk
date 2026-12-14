# Service desk performance
**Vivek Patel · Power BI Project · Power Query · DAX · Python · SQLite**

A simulated January–June 2026 service desk with 600 tickets. The question is where to investigate missed resolution targets first. The generator intentionally makes device tickets harder. These findings describe the sample only.

## Executive summary

| Queue | Resolved | Open | Within target | Compliance |
| --- | ---: | ---: | ---: | ---: |
| Devices | 126 | 17 | 74 | 58.7% |
| Connectivity | 150 | 12 | 122 | 81.3% |
| Identity | 120 | 11 | 99 | 82.5% |
| Applications | 149 | 15 | 126 | 84.6% |
| **Total** | **545** | **55** | **421** | **77.2%** |

Devices accounts for 52 of 124 misses (41.9%). I would sample those tickets by priority and collect assignment and waiting timestamps before recommending changes to staffing. These data cannot distinguish delayed assignment from missing parts.

## Open the report

1. Download the whole project folder, preserving both ServiceDesk subdirectories. Open [ServiceDesk.pbip](ServiceDesk.pbip) in Power BI Desktop with project and enhanced report support. The report entry point is [definition.pbir](ServiceDesk.Report/definition.pbir).
2. Refresh the model. The Power Query partition reads an embedded copy of [tickets.csv](tickets.csv), so there is no personal file path, connection string or gateway.
3. Check the four cards against [benchmark.csv](benchmark.csv). Expect 600 tickets, 55 open, 77.2% compliance and 8.8% reopened.
4. Select Devices on the compliance chart. Inspect the related visuals, then clear the selection. The expected queue counts are above. Check the monthly trend and priority breakdown before interpreting the aggregate.

## Where the calculation can go wrong

Dividing 421 by 600 yields 70.2%. That treats every open ticket as a failure. The defined KPI covers resolved tickets only, so the correct denominator is 545. An unweighted mean of queue percentages is also wrong when queue sizes differ. The report divides counts in the current filter context.

```dax
SLA compliance = DIVIDE([Within target], [Resolved])
```

The [model](ServiceDesk.SemanticModel/model.bim) excludes blank durations and counts equality as within target. A filter with no resolutions should show a blank rate. The 55 open tickets remain visible as a separate operational risk.

## Reproduce and audit

Run from this folder using Python 3.10+. No extra dependencies.

```sh
python check.py
```

[check.py](check.py) checks the embedded CSV against the source, primary keys, status consistency, rollups and eight visual field bindings. It uses [SQLite](audit.sql) as an independent arithmetic check. [build.py](build.py) regenerates the sample and project with seed 42. Run it in a copy because it overwrites generated files and any manual visual edits.

| Field | Definition |
| --- | --- |
| TicketID | Synthetic unique ticket number |
| OpenedMonth | Month opened, not month resolved |
| Queue | Assigned support function |
| Priority | P1, P2 or P3 with illustrative 4, 12 or 24 hour targets |
| Status | Open or Resolved at the sample cutoff |
| Hours | Elapsed resolution hours, blank for open tickets |
| TargetHours | Priority-specific maximum elapsed hours |
| Reopened | Binary marker among resolved tickets |

**Validation boundary.** The sample and model references have been checked independently of Power BI. Opening the report, refreshing DAX and verifying interactions in Windows Power BI Desktop remain acceptance steps. This is editable project source, not a packaged PBIX.

[Portfolio](https://github.com/Vivekp088)

## Validation notes

The initial generator pointed at two incorrect schema paths for the project entry and version metadata. I corrected the paths and rechecked 15 JSON documents against the [Microsoft published schemas](https://github.com/microsoft/json-schemas/tree/main/fabric). This includes the project entry, report and model descriptors, version, report, page metadata, page and eight visual definitions. The model.bim file was checked separately for embedded CSV consistency and field references. Schema validation cannot substitute for a Desktop rendering test.
