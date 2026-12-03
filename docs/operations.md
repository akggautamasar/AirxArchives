# AirArchives operator guide

## Where changes go

The Vercel site is a public read-only build of the repository. It has no admin account, database credentials or write routes. Editorial and import operations run from a separate Git checkout on a trusted Linux computer (local or Oracle). Its Unix account is the admin authorization boundary. Do not give an unrelated user shell access to that checkout, and do not expose the model endpoint or the operator state directory on the web.

The operator uses Python 3.10+ and its standard library. It uses SQLite WAL for its local job queue and normalized catalogue (records, sources and citations) and JSON/JSONL for portable exports. It does not claim to provide a PostgreSQL service or multi-user account storage. The publishing source of truth remains reviewed files in Git. Administrative job and review state is independent of visitor bookmarks and device-local reading notes.

## Inspect, validate and export without network access

From the repository root:

```sh
python3 ops/admin.py dashboard
python3 ops/admin.py validate
python3 ops/admin.py queue --filter markup_review --limit 20
python3 ops/admin.py queue --filter partial_annotation
python3 ops/admin.py queue --filter ready --limit 20
python3 ops/admin.py sync
python3 ops/admin.py export /tmp/airarchives-catalogue.jsonl
python3 ops/admin.py export /tmp/airarchives-catalogue.json --format json
```

`validate` checks unique IDs, allowed full-text rights, source links' structure, and annotation alignment. A valid HTTPS URL is not evidence that a remote page still resolves; external link health and literary correctness need separate checks. Source-markup cases are reported, not silently rewritten. The export contains metadata and provenance, not source full text or private review notes. Link-only works stay link-only. Export and backup refuse to overwrite existing files.

## Enrichment and source jobs

Dry-run and inspection never invoke a model. First configure a separately approved, installed model with an Ollama or other OpenAI-compatible loopback endpoint. An empty model variable stops execution before work starts. Check model quality on a small batch before scaling; a structurally valid result can still mistranslate or misunderstand a verse.

```sh
export AIR_POETRY_MODEL='YOUR_INSTALLED_MODEL'
export AIR_POETRY_ENDPOINT='http://127.0.0.1:11434/v1'
python3 ops/admin.py enqueue enrichment --limit 5
# Substitute the printed job ID for 1:
python3 ops/admin.py run 1 --max-items 5 --delay 1
python3 ops/admin.py jobs 1
python3 ops/admin.py failures 1
```

Use repeated `--record ID` for a handpicked group of eligible works, and `--limit 0` only when you intend to queue the whole remaining eligible corpus. Queue order defaults to shorter ghazals first, then other eligible forms. To checkpoint a run after fewer records, lower `--max-items`; continue the same job ID later. The runner serializes operations per checkout and commits a checkpoint after each record. A killed run can be started again with the same command. Its existing valid overlays are not overwritten. A second shell can run `pause JOB`, `resume JOB`, `cancel JOB` or, after correcting a failure, `retry JOB`. Pause/cancel stop at the next record boundary, not in the middle of a model response or a single source import. Cancel is terminal; create a new job for any remaining eligible records. Retry only requeues failed items and retains their attempt counts.

The only built-in retrieval jobs are `enqueue ghalib-import` (pinned CC0 source and Git object hashes) and `enqueue dictionary-import` (attributed Wiktionary/Kaikki lexical derivative). Running a retrieval job requires `run JOB --allow-network`. Run it in a dedicated checkout or staging branch before touching a deployable branch. Read catalogue and licence manifests before adding any new source. For an authorized HTTPS model endpoint, an explicitly supplied `--allow-network` is required. Check the service's terms and cost first. Supply a required provider key through `AIR_POETRY_API_KEY` using the shell or secret store, never as a CLI argument, in Git, or in a URL. The worker rejects redirects and records only failure type and, when applicable, HTTP/exit code.

## Review and publish

An operator can record decisions against a specific content digest:

```sh
python3 ops/admin.py review RECORD_ID needs_correction --note "Check this compound against the edition"
python3 ops/admin.py review RECORD_ID checked --note "Compared exact source and checked Hindi context"
python3 ops/admin.py reviews
python3 ops/admin.py reviews --all-versions
```

A changed overlay never inherits a previous review by accident. These decisions remain local until an authorized editor explicitly reflects the reviewed status or correction in the corresponding Git files. Neither worker nor review command publishes automatically. To publish, inspect `git diff` (including new overlays), confirm rights and editorial status, run the commands below, then submit or push the reviewed commit through the repository's normal GitHub flow. Do not commit `.var/`, credentials, private notes, or operator databases.

```sh
python3 ops/admin.py validate
python3 -m unittest discover -s ops
python3 scripts/build_site.py
python3 scripts/test_hindi_reader.py
node --check dist/assets/site.js
```

After Vercel reports a successful production deployment, check the public home, original word popups, search and any new pages. For rollback, redeploy the last known-good immutable Vercel deployment or make an authorized Git revert and verify the live site again. Never force-push a rollback over other contributors' changes.

## Optional Ubuntu/Oracle worker

Provisioning is not performed by this repo. On an existing, authorized Ubuntu host, create a dedicated non-login `airarchives` Unix user/group, place its separately writable checkout at `/opt/airarchives/worktree`, and use a restricted administrator account to install the unit from `deployment/systemd/`. Use Python 3.10+, Git and a locally authorized model service; the worker unit is denied non-loopback network by default and does not install or start a model. A service with an Internet listener is unnecessary. Configure `/etc/airarchives/worker.env` following the provided example, owned by root and mode 0600. It supplies the non-secret model and loopback URL. Let systemd manage the private `/var/lib/airarchives` state directory, or precreate it owned by the worker user and mode 0700 before initial enqueue. Operators should set a restrictive umask when manually running commands.

```sh
# After provisioning the account, checkout, state directory and model:
sudo install -o root -g root -m 0644 deployment/systemd/airarchives-worker@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo -u airarchives /usr/bin/python3 /opt/airarchives/worktree/ops/admin.py \
  --state /var/lib/airarchives/state.sqlite enqueue enrichment --limit 5
# Substitute the printed job ID:
sudo systemctl start airarchives-worker@1.service
sudo systemctl status airarchives-worker@1.service
sudo journalctl -u airarchives-worker@1.service -n 60 --no-pager
```

The oneshot unit is bounded to ten records, with a timeout and no automatic retry against a failed model. Inspect script-level progress with `jobs` and `failures`, then re-run the unit on a queued checkpoint or explicitly retry failures. Use an administrative shell for the networked source jobs; they are deliberately not allowed through the model worker unit. Public HTTPS, CDN and rollback remain on Vercel. No reverse proxy or public worker port should be needed for this topology.

## Backup and restoration

Backup the checkout separately through its approved Git remote. Before maintenance, capture job/review state using the SQLite online backup API (not a raw copy of a live WAL file):

```sh
python3 ops/admin.py backup /secure/backups/airarchives-2026-12-03.sqlite
python3 ops/admin.py --state /secure/restored/state.sqlite restore /secure/backups/airarchives-2026-12-03.sqlite
python3 ops/admin.py --state /secure/restored/state.sqlite jobs
```

Compare restored state and inspect any interrupted job before running it. Stop active workers before swapping state. Default state is `.var/state.sqlite`; when using the Ubuntu worker, supply `--state /var/lib/airarchives/state.sqlite` consistently and store off-host backups according to the operator's policy. Do not publish database snapshots or notes.

## Local verification

`python3 -m unittest discover -s ops -v` exercises HTTP generation with an isolated fixture model, pause/resume and checkpointing, redundant-job skips, failures/retries, endpoint protections, SQLite catalogue/export, non-overwriting backups, path checks and checkout locking. It does not assert model quality or that an Oracle host is already deployed. The Vercel release is separate from optional Oracle provisioning.


## Oracle Airarchiveingest bridge

The separate ingestion manager now exports reviewed records with private evidence and drafts removed. In the manager download **approved ZIP**, not private review ZIP. In a trusted checkout of AirxArchives:
```
python3 scripts/import_ingested_release.py /path/to/poetry-approved.zip --confirm-publication
python3 scripts/build_site.py
```
Review the staged data file and generated /poetry/archive/ pages. The importer refuses pending records, held records, unknown source paths, invalid hashes, missing attribution, and conflicting published IDs. Only commit the reviewed JSONL after verifying all text, source URLs and publication rights. The static site does not connect to the private Oracle server. No draft corpus is included in this upgrade.
