# Repository Ingestion Report — `appsmithorg/appsmith`

- **Ingested At:** `2026-12-12T18:17:25.373476+00:00`
- **Repository URL:** `https://github.com/appsmithorg/appsmith`
- **Immutable Commit SHA:** `da11ada9a8c1b2eda5f9a02d6487cc914b3fa831`
- **Snapshot ID:** `snap_6fd4d5cbeb273b75816f410b`
- **Files Analyzed / Excluded:** `14216` / `8`
- **Primary License:** `Apache-2.0`
- **Reuse Assessment:** PERMISSIVE_REUSE_ELIGIBLE (Apache-2.0)

## Focus Areas
- Configurable UI architecture
- Data-source connectors
- API/query execution
- Forms
- Plugins and permissions

## Software DNA & Coverage
- **Modules Parsed:** `7022` (`full=6`, `partial=7016`, `unsupported=7194`, `parse_error=0`)
- **Dependency Edges:** `29467`
- **Entrypoints:** `523`
- **Routes / Models / Migrations:** `6` / `4824` / `224`
- **Config Requirements:** `226`

## Workflow & Permission Analysis
- **State Transitions Observed:** `35`
- **Events & Background Jobs Observed:** `33`
- **Auth Boundaries Observed:** `0`
- **Ownership Rules Inferred:** `1`

## Extracted Capability Candidates
- `.github` (`component`, 9 files, 0 models, 10 interfaces, license=`Apache-2.0`)
- `app` (`subsystem`, 7005 files, 4824 models, 6 interfaces, license=`Apache-2.0`)
- `deploy` (`component`, 7 files, 0 models, 10 interfaces, license=`Apache-2.0`)
- `appsmith-blueprint` (`blueprint`, 607 files, 4824 models, 6 interfaces, license=`Apache-2.0`)

## License & Provenance Report
- `LICENSE`: `Apache-2.0`
- `app/client/src/assets/fonts/custom/inter/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/monteserrat/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/noto-sans/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/nunito-sans/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/open-sans/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/poppins/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/roboto/license.txt`: `Apache-2.0`
- `app/client/src/assets/fonts/custom/rubik/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/twemoji/license.txt`: `MIT`
- `app/client/src/assets/fonts/custom/ubuntu/license.txt`: `MIT`
- `app/client/src/ce/utils/licenseHelpers.tsx`: `detected`
- `app/client/src/ee/utils/licenseHelpers.ts`: `detected`
- `app/server/appsmith-server/src/main/java/com/appsmith/server/constants/LicensePlan.java`: `detected`
- `app/server/appsmith-server/src/main/java/com/appsmith/server/domains/License.java`: `detected`
- `app/server/appsmith-server/src/main/java/com/appsmith/server/domains/ce/LicenseCE.java`: `detected`

## Test & Runtime Report
- **Frameworks Detected:** `none`
- **Runtime Requirements:** `docker`
- **Tests Discovered:** `475`
- **Tests Executed:** `False` (`unrun_reason=execution_not_requested`)
- **Evidence-Backed Maturity Cap:** `L2`
