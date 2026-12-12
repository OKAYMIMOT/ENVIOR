# Repository Ingestion Report — `apache/superset`

- **Ingested At:** `2026-12-12T18:19:03.965104+00:00`
- **Repository URL:** `https://github.com/apache/superset`
- **Immutable Commit SHA:** `026074efed3853cfa12cd1b35a496c351e46ddba`
- **Snapshot ID:** `snap_2355978f6f1f07b1d10ce72e`
- **Files Analyzed / Excluded:** `12449` / `5`
- **Primary License:** `Apache-2.0`
- **Reuse Assessment:** PERMISSIVE_REUSE_ELIGIBLE (Apache-2.0)

## Focus Areas
- Analytics architecture
- Query execution
- Database connectors
- Visualization plugins
- Dashboard composition and permissions

## Software DNA & Coverage
- **Modules Parsed:** `8307` (`full=3547`, `partial=4760`, `unsupported=4142`, `parse_error=0`)
- **Dependency Edges:** `50819`
- **Entrypoints:** `290`
- **Routes / Models / Migrations:** `255` / `5122` / `506`
- **Config Requirements:** `129`

## Workflow & Permission Analysis
- **State Transitions Observed:** `238`
- **Events & Background Jobs Observed:** `1190`
- **Auth Boundaries Observed:** `2`
- **Ownership Rules Inferred:** `201`

## Extracted Capability Candidates
- `.github` (`component`, 4 files, 1 models, 10 interfaces, license=`Apache-2.0`)
- `RELEASING` (`component`, 3 files, 0 models, 10 interfaces, license=`Apache-2.0`)
- `examples` (`component`, 4 files, 1 models, 6 interfaces, license=`Apache-2.0`)
- `superset` (`subsystem`, 1761 files, 481 models, 1 interfaces, license=`Apache-2.0`)
- `superset-core` (`component`, 62 files, 8 models, 10 interfaces, license=`Apache-2.0`)
- `superset-embedded-sdk` (`component`, 12 files, 12 models, 10 interfaces, license=`Apache-2.0`)
- `superset-extensions-cli` (`component`, 18 files, 0 models, 10 interfaces, license=`Apache-2.0`)
- `superset-frontend` (`component`, 4671 files, 4478 models, 10 interfaces, license=`Apache-2.0`)
- `superset-websocket` (`subsystem`, 10 files, 17 models, 2 interfaces, license=`Apache-2.0`)
- `superset-blueprint` (`blueprint`, 391 files, 5122 models, 255 interfaces, license=`Apache-2.0`)

## License & Provenance Report
- `LICENSE.txt`: `Apache-2.0`
- `NOTICE`: `detected`
- `superset-core/LICENSE.txt`: `Apache-2.0`
- `superset-extensions-cli/LICENSE.txt`: `Apache-2.0`

## Test & Runtime Report
- **Frameworks Detected:** `pytest`
- **Runtime Requirements:** `docker, python`
- **Tests Discovered:** `2099`
- **Tests Executed:** `False` (`unrun_reason=execution_not_requested`)
- **Evidence-Backed Maturity Cap:** `L2`
