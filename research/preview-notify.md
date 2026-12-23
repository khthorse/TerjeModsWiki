# Private iMac preview notifications

Leave `PREVIEW_NOTIFY_ENABLED` unset until ready. A separate workflow runs after
**Validate and deploy wiki** completes on the default branch (`main`).
Only successful main pushes and manual main builds qualify. The runner sends
an empty POST through encrypted Tailscale. HTTP 202 means queued. The listener
touches one file, systemd consumes it before sync and checks again on exit.
Repeated requests collapse into one pending refresh. The existing timer and
path start the same service. A bounded flock wait also serializes direct calls.
A failed refresh or missed wakeup is retried on the next timer tick.
There is no checkout on the runner, inbound SSH, runner on the Mac, or change
to Caddy or Pages.

## Inspect first

On the Linux iMac use Bash. Keep the five-minute timer running. Inspect locally,
without recording or sharing output that may contain secrets.

```bash
systemctl list-timers --all | grep -iE 'wiki|terje|preview'
read -rp 'Timer name including .timer: ' TIMER
SYNC=$(systemctl show "$TIMER" -p Triggers --value)
systemctl cat "$TIMER" "$SYNC"
systemctl show "$SYNC" -p User -p Group -p ExecStart -p FragmentPath -p DropInPaths
ACCOUNT=$(systemctl show "$SYNC" -p User --value)
IP=$(tailscale ip -4)
ip -4 addr show tailscale0
systemctl --version
uname -r
command -v gh jq flock python3 openssl
read -rp 'Absolute installed sync-preview.sh path: ' SCRIPT
read -rp 'Absolute effective TERJE_PREVIEW_ROOT: ' ROOT
readlink "$ROOT/current"
```

These examples require system units, one non-root static user, Type=oneshot
without RemainAfterExit, native tailscale0 on Linux >=5.7 (unprivileged device
binding), systemd >=247 and Python >=3.9. Stop and adapt if using user units,
a container, a different trigger, or a service unable to access /run/wiki-preview.
Confirm the actual script path, HOME, root (default ~/docker/terjemods-preview),
and existing read-only Actions credential for this repo (private file mode 0600
or systemd credential). Keep them unchanged. Confirm the service normally
finishes within ten minutes. Check the timer uses OnUnitActiveSec or
OnUnitInactiveSec and record its original settings. Verify the new filenames
and backup below are unused.

## Restrict the tailnet first

In Tailscale Admin → Access controls, merge these entries into existing sections.
Replace IMAC_TS_IP with the single IPv4 from above and OTHER_TS_IP with a
different real tailnet peer for the negative test. Preserve existing device
ownership, tags and required user access. Do not grant CI ownership of other tags.

```json
{
  "tagOwners": {"tag:wiki-preview-ci": ["autogroup:admin"]},
  "hosts": {"wiki-imac": "IMAC_TS_IP"},
  "grants": [
    {"src": ["tag:wiki-preview-ci"], "dst": ["wiki-imac"], "ip": ["tcp:8787"]}
  ],
  "tests": [
    {"src": "tag:wiki-preview-ci", "accept": ["wiki-imac:8787"],
     "deny": ["wiki-imac:22", "wiki-imac:80", "wiki-imac:443", "OTHER_TS_IP:8787"]}
  ]
}
```

Grants and legacy ACLs are additive. Inspect **all** source selectors including
`*`, tag groups and address ranges, destinations, subnet routes, SSH rules
and default allow-all. Use the policy preview for the CI tag and confirm its
only destination is this host TCP 8787. Add deny tests for other sensitive
hosts/ports and an unauthorized peer to wiki-imac:8787. Save only when tests
pass and unrelated access is preserved. If broad rules also permit CI, narrow
their sources to the intended existing identities first or leave disabled.
Do not open a LAN/WAN firewall port, forward ports, use Funnel or proxy this
endpoint. If host filtering requires an exception, limit it to tailscale0,
the iMac Tailscale IPv4 and TCP 8787.

In Admin → Trust credentials create a [federated identity](https://tailscale.com/kb/1581/workload-identity-federation)
for GitHub Actions, issuer `https://token.actions.githubusercontent.com`,
exact subject `repo:khthorse/TerjeModsWiki:ref:refs/heads/main` (default GitHub
subject format). Require exact additional claims wherever supported:

- `repository` = `khthorse/TerjeModsWiki`
- `ref` = `refs/heads/main`
- `event_name` = `workflow_run`
- `workflow_ref` = `khthorse/TerjeModsWiki/.github/workflows/notify.yml@refs/heads/main`

If using immutable/custom subjects, match the actual main subject exactly.
Never loosen to a wildcard. Subject alone permits other OIDC jobs on main
if additional claims are unavailable. Protect main and require review for
workflow changes. Select only Auth Keys (write, `auth_keys`) scoped only to
`tag:wiki-preview-ci`. Save client ID and generated audience for the
[official action](https://github.com/tailscale/github-action/tree/v4.4.0)
(pinned v4.4.0, ephemeral runner). No reusable key or OAuth secret.

## Install reviewed files

Transfer only the reviewed files from tools/preview to a staging directory on
the iMac. Run there in the same shell with tracing disabled. The listener reads
only a local systemd credential. The sync service keeps its own GitHub access.

```bash
set +x
sudo install -d -m 700 /etc/wiki-preview
sudo sh -c 'set -C; umask 077; openssl rand -hex 32 > /etc/wiki-preview/token'
sudo install -d -m 755 /usr/local/lib/wiki-preview
sudo install -m 644 notify.py /usr/local/lib/wiki-preview/
sudo cp -a -- "$SCRIPT" "$SCRIPT.before-notify"
sudo install -m 755 sync-preview.sh "$SCRIPT.new"
sudo mv -T "$SCRIPT.new" "$SCRIPT"
D=/etc/systemd/system
sudo mkdir -p "$D/$SYNC.d"
sudo install -m 644 preview-sync.conf "$D/$SYNC.d/90-preview-notify.conf"
sed "s/@USER@/$ACCOUNT/g;s/@IP@/$IP/g" wiki-preview-notify.service |
  sudo tee "$D/wiki-preview-notify.service" >/dev/null
sed "s/@SYNC@/$SYNC/g" wiki-preview-notify.path |
  sudo tee "$D/wiki-preview-notify.path" >/dev/null
sudo systemd-analyze verify "$D/wiki-preview-notify.service" "$D/wiki-preview-notify.path"
sudo systemctl daemon-reload
sudo systemctl enable --now wiki-preview-notify.path wiki-preview-notify.service
sudo ss -ltnp 'sport = :8787'
sudo systemctl start "$SYNC"
systemctl status "$SYNC" wiki-preview-notify.{service,path}
```

Expect only the tailnet address on tailscale0. Check for startup failures
(including device binding restrictions). Never fall back to a wildcard bind.

## Verify and enable

From an authorized tailnet test machine (temporarily grant just TCP 8787 to
that device if needed, then remove that rule), set IP to the same address.
On a denied peer repeat the first request and expect a connection failure.
From the LAN try the iMac LAN address and expect no listener. Never send the
token in these negative checks.

```bash
URL="http://$IP:8787/refresh"
curl -q --noproxy '*' -m 6 -i -d '' "$URL"                       # 403
curl -q --noproxy '*' -m 6 -i -d '' -H 'Authorization: Bearer wrong' "$URL" # 403
curl -q --noproxy '*' -m 6 -i -d 'run=1' "$URL"                  # 400
curl -q --noproxy '*' -m 6 -i -d '' "$URL/other"                 # 404
```

For a manual positive test, use a secure password manager to transfer the
token to the authorized machine (no shell history, screen sharing or logs).
From Bash:

```bash
set +x
read -rsp 'Token: ' TOKEN; echo
for i in 1 2 3; do
  printf 'Authorization: Bearer %s\n' "$TOKEN" |
    curl -q --noproxy '*' -m 10 -i -H @- -d '' "$URL"
done
unset TOKEN
```

Expect 202 and one or more successful checks. On the iMac inspect
`sudo journalctl -u wiki-preview-notify.service -u wiki-preview-notify.path -u "$SYNC" --since '10 minutes ago'`
and `readlink "$ROOT/current"`. Repeat during a download and verify a subsequent
sync checks GitHub again, the marker disappears and the newest valid build wins.
For offline regression tests run `python -m unittest discover -s tests -p test_preview_notify.py`
on a Linux development machine with Bash, GNU coreutils, flock and jq.

In repository Settings → Secrets and variables → Actions add repository
**secrets** PREVIEW_TS_CLIENT_ID, PREVIEW_TS_AUDIENCE, PREVIEW_TS_IPV4
(the plain tailnet IPv4), PREVIEW_NOTIFY_TOKEN (the 64 hex characters).
With an existing authorized maintainer gh session on the host, the last two
can be set without displaying them:

```bash
printf %s "$IP" | gh secret set PREVIEW_TS_IPV4 -R khthorse/TerjeModsWiki
sudo cat /etc/wiki-preview/token | tr -d '\n' |
  gh secret set PREVIEW_NOTIFY_TOKEN -R khthorse/TerjeModsWiki
```

Do not grant the sync account write access. After merge, confirm main is
still default. Set repository **variable** PREVIEW_NOTIFY_ENABLED to `true`.
In Actions → Validate and deploy wiki → Run workflow select main. Verify
the notify job starts after success, the ephemeral node disappears after
cleanup and the journal shows refresh **before** the next timer tick. Compare
`jq . "$ROOT/current/preview-info.json"` and the link to that run's SHA and ID.
Check the existing private preview URL. Inspect skipped jobs or absent runs
for PRs, forks, failures, cancellations and release (do not create a release
to test). Stop the listener briefly during another manual main build with
`sudo systemctl stop wiki-preview-notify.service`. Verify notification failure
does not fail the build and the timer catches up within its normal interval
plus download time. Restart with `sudo systemctl start wiki-preview-notify.service`
and verify another successful delivery. If rate limited, fix the cause then
reset failed units and restart the path watch.

## Reduce polling only after live verification

For the inspected interval timer (no calendar or other recurring triggers),
add a dedicated drop-in. Preserve its boot trigger. Check effective next fire.

```bash
sudo mkdir -p "$D/$TIMER.d"
printf '[Timer]\nOnUnitActiveSec=\nOnUnitInactiveSec=\nOnUnitInactiveSec=30min\n' |
  sudo tee "$D/$TIMER.d/90-preview-fallback.conf" >/dev/null
sudo systemctl daemon-reload
sudo systemctl restart "$TIMER"
sudo systemctl start "$SYNC"
systemctl list-timers --all "$TIMER"
```

An empty monotonic directive resets other monotonic triggers too. If the
original timer used OnBootSec or OnStartupSec, re-add that original line
after the resets in this drop-in and reload/restart as above.

## Roll back

Set PREVIEW_NOTIFY_ENABLED to `false`, cancel any in-flight notification,
then run in the same shell (or rediscover the variables above):

```bash
sudo systemctl disable --now wiki-preview-notify.path wiki-preview-notify.service
sudo rm -f "$D/$TIMER.d/90-preview-fallback.conf" "$D/$SYNC.d/90-preview-notify.conf"
sudo cp -a "$SCRIPT.before-notify" "$SCRIPT.restore"
sudo mv -T "$SCRIPT.restore" "$SCRIPT"
sudo systemctl daemon-reload
sudo systemctl restart "$TIMER"
sudo systemctl start "$SYNC"
systemctl list-timers --all "$TIMER"
```

Verify five-minute polling and the current link. Revoke the dedicated identity,
remove its policy entries and GitHub secrets, and delete the unused local
token. No Caddy, release, or site directory changes are needed.
