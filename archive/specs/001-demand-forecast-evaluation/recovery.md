# Feature 01 Golden Demo recovery

The post-import snapshot `feature01-20261202-181418` contains the live `lmd.localhost` database and Files for **LED Manufacturing Demo**. Restore the snapshot to recover the existing Sales Orders, certified history, and legacy Forecast Versions in place. No historical import or regeneration is required.

## Snapshot and private configuration

- Cloud copy: `/workspace/development/led-golden-backups/feature01-20261202-181418`. The owner confirmed the original copy at `~/LED-ERP-Backups/feature01-20261202-181418` on macOS. The Cloud workspace cannot verify or update that copy.
- The 24 original `SHA256SUMS` entries match and the database, Files, supplementary private files, application source and asset archives are readable. All 215 archived app files match the candidate manifest. The original checksum file has SHA-256 `441f03b3808adf9fba72402fb6872d8b5915873d79b7db3556b9f1f8d789ec77`.
- `config/site-private-extra.tar.gz` contains `feature01-authorizations.json`, the actual site-private owner policy, and `feature01-legacy-cutover-v1.json`, the legacy seal input. Both matched the live files byte for byte. `config/site_config.json` preserves the existing site encryption key. The native site-config backup also contains the key. `config/common_site_config.json` and `config/apps.txt` matched the Bench files.
- `supplement-20261205/` adds the exact deployed `Procfile.runtime` and its own `SHA256SUMS`. The process file covers web, Socket.IO, scheduler and worker. Transfer this folder alongside the original package when using the macOS copy. Keep backup and supplement directories private (`0700`) and credential-bearing files private (`0600`). Use a protected transfer and keep configuration values out of command output and evidence.

## Restore to a compatible destination

1. Use an authorized, isolated Frappe Bench on the destination computer with compatible MariaDB and Redis. Keep the logical Frappe site ID `lmd.localhost`, even if the destination uses a different public hostname. Both Feature 01 policy and Version seals bind to the logical site ID. A logical site rename needs a separately reviewed migration of those bindings. The exact existing schema and app versions are the recovery baseline.
2. Verify both manifests before staging. Use Frappe 16.56.0 (`49789a1711d4dde2be9c6888efe35651465f4b64`), ERPNext 16.54.0 (`495380b59c8701629f25089bd3807e6ddf7f26c6`), and `led_planning` 0.1.0. Restore `release/led_planning.tar.gz` into the app source directory and make the Bench app mapping and Python environment resolve to it. Verify all 215 entries in `release/candidate-source.json` (manifest SHA-256 `55b21e15ecfecd11cba13b6a7f786322dd670ab4ba44790129fed511cb1196c8`). Restore the app assets under `sites/assets/led_planning` from `release/led-planning-assets.tar.gz` and use the archived `assets.json` and `assets-rtl.json` with matching native assets. The stored app list contains `frappe`, `erpnext`, and `led_planning`.
3. Keep the destination listener, scheduler, workers and outbound integrations isolated. Prepare a separate destination database and site configuration. Preserve the original encryption key and any previous seal keys exactly. Set destination-specific database, Redis, port and routing values without copying the original service endpoints or overwriting destination credentials. Use the archived common configuration and runtime process file as references for the equivalent destination services.
4. From the destination Bench, restore the complete native backup using its restore-capable database operator. The following commands verify both manifests and select the three exact snapshot files. Native restore replaces the destination site database and uploaded Files.

   ```sh
   golden=/secure/path/feature01-20261202-181418
   (cd "$golden" && sha256sum -c SHA256SUMS)
   (cd "$golden/supplement-20261205" && sha256sum -c SHA256SUMS)
   snapshot="$golden/database/20261203_011418-lmd_localhost"
   bench --site lmd.localhost restore "${snapshot}-database.sql.gz" \
     --with-public-files "${snapshot}-files.tar" \
     --with-private-files "${snapshot}-private-files.tar"
   ```

5. Restore the two named policy and cutover files from `config/site-private-extra.tar.gz` to `sites/lmd.localhost/private/` with mode `0600` and the destination site owner. Confirm the destination site config still has the original encryption key, appropriate database credentials and isolated service settings. Preserve the restored import maintainer's disabled status and revoked credentials.
6. Before opening the destination, compare against `evidence/final-reconciliation.json` and the archived batch/effect records. Expect `SYN-SO-20270101-v1` certified from **2024-01-01 through 2026-12-01**, 54 reconciled batches, 1,066 reservation-disabled Closed Sales Orders, 2,521 lines, 3,198 observations, and 28,771 Nos. The certified prefix SHA-256 is `e30aec5f8f2bbc3d7f620dae6ba5193eb0e3bf34e22e73220037a02cfab8ed9d`. Verify the five original Approved Versions and their seals, the stock and ledger baseline, and read-only Desk, Forecast Evaluation, Generate Forecast, Forecast Version, MM and MTS access. Confirm no history is exposed beyond the certified cutoff. Enable normal runtime only after these checks pass.

Earlier isolated recovery verified the **pre-T039** production backup across 774 SQL objects. The **post-T039 full Golden Backup restore is unexecuted**. This record establishes checksum verification, archive readability and the presence of required recovery inputs. See the [T040 acceptance package](acceptance.md).
