# Fusion Audit V2 — Event-based practice analysis

Extract into the repository root, overwriting only the extension's V1 files. Original VinUni scripts and existing human review records are untouched. Requires NumPy and PyYAML. No Docker, GPU, cloud, image rendering, or holdout access.

## Test in the isolated synthetic workspace

```bash
python -m unittest discover -s ket-qua/tinh-nang/fusion_audit -v
python ket-qua/tinh-nang/fusion_audit/pipeline.py analyze --data day27_fake_data --synthetic-expected SYNTHETIC_EXPECTED.json
```

Real practice, only if coach authorizes AI-assisted code:

```bash
python ket-qua/tinh-nang/fusion_audit/pipeline.py validate --data data
python ket-qua/tinh-nang/fusion_audit/pipeline.py health --data data
cp -n templates/thresholds.yaml ket-qua/thresholds.yaml
# Justify and edit the provisional thresholds using real practice statistics.
python ket-qua/tinh-nang/fusion_audit/pipeline.py analyze --data data
```

Analyze reuses existing official flags (including confirmations). Make sure they were generated from exactly the current input and thresholds; if not, back them up and regenerate with the official checker before analysis. The tool does not automatically prove their provenance. `plan` reuses the last advanced flags; rerun `analyze` when inputs/thresholds change. Never mix fake outputs with official data; run the synthetic fixture in a separate temporary checkout. `--synthetic-expected` is for the explicitly named fake fixture only. Do not submit its output.

## Outputs

All V2 analysis outputs go into `local/day27_analysis/`:

- `events.csv`: raw flags grouped by sequence, family, camera/track, overlapping or adjacent frame interval. Original raw CSVs remain separate. Grouped intervals are suspect windows, not exact per-frame labels. Event IDs are regenerated per run.
- `advanced_flags.csv`: experimental acceleration and ground support flags.
- `camera_analysis.csv`: original and filtered CUSUM results, filtered residual/track regression statistics, excluded sample count, and tentative camera hypothesis. Filters suspect label windows, unless all constituent flags were rejected; CUSUM requires two parked witnesses per frame and a contiguous initial baseline. Missing evidence can suppress an alarm; absence of an alarm is not proof of cleanliness. Regression remains a proxy, not physical time delay.
- `audit_plan.csv`: event-first greedy selection, unmatched-but-visible projection support, optional extra witnesses to cover raw flags and compare parked/moving vehicles. Blank residual means unmatched, not zero. Does not open images or consume budget itself; default reserve six. Stops when it cannot add an event, raw flag or witness type. These proposals do not guarantee the rubric's manual sampling requirements; check each rule and verify at least three flags or all if fewer. Existing log records count toward limits, even when a past opening can be reused.
- `event_coverage.csv`: proposed coverage, not human-confirmed coverage.
- `unrouted_events.csv`: events with no visible candidate, requiring manual LiDAR/metadata review. Budget-limited events can be identified by zero coverage in the coverage table.
- `reuse_candidates.csv`: possible review of already opened images without charging another open.
- `synthetic_benchmark.json`: optional event-level one-to-one matching to our own planted fixture, using same family/scope and overlapping interval; temporal IoU and onset error reported separately. Not a course recall estimate.

`checked` and `correct` remain manual; cause candidates are hypotheses, not verdicts. No automatic QC6, Git tag or official holdout run. Advanced flags remain experimental, not integrated into official `rules_on`; register/validate with coach before lock if using as official B/C rules. Do not change the 0.5 degree lot criterion. Follow the official holdout procedure in ngay-27/lab-27.md. The planner can be used for the optional feature workshop only after real evidence and before/after measurement with actual reviews. Ground estimates and nearest-centre matches can be wrong in complex scenes. No proof of real-world generalization.

# V3 — Manual verification and decision support

V3 supersedes V2's reuse policy: `analyze` recomputes the official flags and fingerprints the practice numeric inputs, engine and threshold file; reviewed flags are preserved only with identical identities and provenance. `plan` refuses stale/missing provenance. Do not edit files concurrently with the CLI. Use one designated logkeeper. Older manually checked flags without a V3 evidence link require manual reconciliation before the lock gate; keep backups, never silently reset evidence.

```bash
python -m unittest discover -s ket-qua/tinh-nang/fusion_audit -v
python ket-qua/tinh-nang/fusion_audit/pipeline.py analyze --data day27_fake_data --synthetic-expected SYNTHETIC_EXPECTED.json
python ket-qua/tinh-nang/fusion_audit/review.py status
python ket-qua/tinh-nang/fusion_audit/review.py flags
```

The status command writes `rule_coverage.csv`, `review_report.md` and `qc6_draft.csv` under `local/day27_analysis/`. Counts follow the registered six rules (`yaw_flip` is produced by `size_drift`). With no human review, precision/recall are N/A and every camera stays Hold. The router's proposed opens are not actual openings or proof of rubric coverage. Review raw flags (including separate overlapping flags) until coverage is met. More than one flag can be explicitly confirmed from a single completed image review when scope and evidence match. A single frame may be insufficient for a temporal flag; inspect additional evidence as necessary. Tool cannot tell if user really viewed the image or whether a human conclusion is correct.

## Actual review workflow (use real values, not example findings)

```bash
R=ket-qua/tinh-nang/fusion_audit/review.py
python "$R" flags
python "$R" open sequence_02 12 cam03 P03 --reviewer P1 --reason 'Calibration witness'
# The command records one budgeted opening (ID printed). Open that actual image in CVAT.
python "$R" finish OPEN_ID --finding 'ACTUAL_OBSERVATION'
python "$R" confirm FLAG_ID OPEN_ID yes --note 'ACTUAL_EVIDENCE_FOR_THIS_FLAG'
python "$R" status
```
Replace OPEN_ID and FLAG_ID with IDs printed by the CLI; `yes` or `no` is a human judgement. Do not use literal placeholder findings. No CVAT image is automatically opened by this CLI. Pending openings count against budget; duplicate (seq,frame,cam) openings are rejected. Existing openings may be reused with their ID; `opens` lists IDs. Track count is attributed to the recorded primary track; keep logkeeper's attribution consistent. Default practice reserve is six, can be changed explicitly; hard limits are 30 total, 10/seq, 3/track. `miss` explicitly records an independently noticed, evidence-linked missing fault: see `review.py miss --help`. The recall reported is only an observed-event estimate, not full-dataset recall. Synthetic benchmark is separate.

## Official lock and holdout (real data only)

Complete TEAM.md, health CSVs, six threshold reasons and manual `check_report.md` using the generated draft; check every required rule. `python "$R" lock-check` validates numeric fingerprints, raw flags, review evidence and labkit's flags checkpoint. Then manually follow the repo's git commit/tag/push instructions. The tool never creates/pushes the tag. After coach releases sequence 05, `python "$R" holdout` verifies the local tag's locked files and audit prefix, then invokes the original checker once. An attempt marker is written before invocation; failed attempts require coach guidance. It does not verify remote push or prevent manual bypass, and does not open holdout during practice analysis. Do not use it in fake workspace. Keep the local evidence ledger and attempt marker intact. `check_report.md` and submission decisions remain the team's responsibility. V3 does not register experimental rules in official `rules_on`.

## QC6

`python "$R" decide --help` describes explicit per-camera decisions. Release needs completed camera evidence, no sync signature and no unresolved/confirmed relevant flags or recorded misses. Rework needs confirmed related evidence plus a condition. Hold is the safe default. Use `status` to regenerate drafts; camera-less track flags are not triplicated in camera counts, and must be scoped separately in decision.md. This conservative policy can require more manual evidence than the rubric. `export-qc6` requires official holdout, local lock validation and 15 explicit decisions, will not overwrite existing qc6.csv. Review the draft and finish decision.md, group/individual reports and PDF yourself. The CLI is not a dashboard, multi-user database or transactional CVAT integration.

## V3 testing scope

Unit tests exercise evidence linking, budgets, rejected confirmations, review coverage, safe default decisions, missed-event handling and blocked holdout. Actual holdout success and CVAT human review must be tested by the team at the authorized time. No fabricated actual audit findings or official results are distributed.

# V4 — Fusion Audit Console (local dashboard)

V4 includes all V3 modules plus `dashboard.py`, `dashboard.html` and `test_dashboard.py`. Extract from repository root. No extra Python packages beyond the existing NumPy/PyYAML requirements; HTML/CSS/JS has no CDN, external network or image endpoints. Runs on Python 3.10+ and macOS/Linux. Use the one designated logkeeper's computer; do not run CLI mutations concurrently with the dashboard or share the server externally.

Synthetic workspace (keep completely separate from actual submission):

```bash
python -m unittest discover -s ket-qua/tinh-nang/fusion_audit -v
python ket-qua/tinh-nang/fusion_audit/dashboard.py --synthetic
```

Real repository, after authorization and unpacking coach practice dataset into `data/`:

```bash
python ket-qua/tinh-nang/fusion_audit/dashboard.py
```

Open `http://127.0.0.1:8765` if the browser does not open automatically. If port is busy, add `--port 8766`. `Ctrl+C` stops the server. Do not run on a public server. Browser is bound to loopback; mutation requests require the local page token and same origin. The server is single-operator and sequential; not a shared team database.

Six tabs: overview, event/raw flag inspection, camera and track metrics, manual review, QC6 decisions, and pipeline/lock status. Pipeline buttons invoke the original V3 CLI; no arbitrary shell commands. Prepare and justify `ket-qua/thresholds.yaml` yourself first. The dashboard reads the numeric outputs; it does not serve camera images, launch a CVAT task, modify calibration or automatically validate human observations. `Analyze` recomputes practice flags, `Replan` updates the proposals. Replan after reviewing; some displayed camera metrics only update on Analyze. Each actual open must be recorded separately, then inspected in CVAT and completed with a genuine finding. Raw flag confirmation requires a matching completed opening. A blank residual is unmatched, not zero. One camera review does not prove the full temporal interval. The workspace fingerprint is checked before evidence/decision mutations. Synthetic mode blocks official export/lock. Do not mix synthetic review data into the real checkout. The git tag/push and official one-time holdout command remain manual; follow coach rules and V3 instructions above. The interface does not make automatic release decisions or generate a final PDF. For actual B/C submission rules, register and validate the experimental rules as authorized before lock.

Tests: 44 unit tests passed (36 existing + 8 dashboard), and HTTP integration exercised actual V3 review CLI in an isolated fixture (open, finish, confirm, Rework, status/QC6 draft). The fixture used a replayed official flag and stub engine files for provenance hashing; no end-to-end new engine run was claimed. JavaScript syntax checked with Node. Automated Chromium rendering was blocked by environment policy; visual and click-through testing on Mac remain outstanding. Real data, CVAT, and official holdout have not been tested.
