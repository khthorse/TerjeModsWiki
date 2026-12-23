import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import unittest

from tools.preview.notify import Listener, Trigger

SYNC = Path(__file__).resolve().parents[1] / "tools/preview/sync-preview.sh"


class Notifications(unittest.TestCase):
    def test_trigger(self):
        with tempfile.TemporaryDirectory() as tmp, Listener(("127.0.0.1", 0), Trigger) as server:
            server.pending = Path(tmp) / "pending"
            server.authorization = b"Bearer test"
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(thread.join)
            self.addCleanup(server.shutdown)

            def request(method="POST", path="/refresh", token="Bearer test", body=b"", **headers):
                conn = http.client.HTTPConnection(*server.server_address, timeout=2)
                if token:
                    headers["Authorization"] = token
                conn.request(method, path, body, headers)
                status = conn.getresponse().status
                conn.close()
                return status

            self.assertEqual(request(token=None), 403)
            self.assertEqual(request(token="Bearer wrong"), 403)
            self.assertEqual(request(path="/refresh?run=1"), 404)
            self.assertEqual(request(method="GET"), 501)
            self.assertEqual(request(body=b"run=1"), 400)
            self.assertEqual(request(**{"Transfer-Encoding": "chunked"}), 400)
            self.assertFalse(server.pending.exists())
            for _ in range(2):
                self.assertEqual(request(), 202)
            self.assertEqual(list(Path(tmp).iterdir()), [server.pending])
            server.pending.unlink()  # ExecStartPre consumes this batch
            self.assertEqual(request(), 202)
            self.assertTrue(server.pending.exists())


    @unittest.skipUnless(shutil.which("flock") and shutil.which("jq"), "Linux host tools")
    def test_serial_download_and_stale_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gh = root / "gh"
            gh.write_text("""#!/bin/bash
set -eu
if [[ $1 == api ]]; then
    if [[ $2 == *workflows* ]]; then
        [[ $2 == *branch=main*status=success* ]]
        jq -r "$4" latest
    else
        printf '%040d' "${2##*/}"
    fi
    exit
fi
[[ $1 == run && $2 == download && $7 == terjemods-preview ]]
if [[ $3 == 11 ]]; then
    echo downloading
    read -r resume
fi
mkdir "$9/website"
echo 'DEVELOPMENT BUILD' > "$9/index.html"
echo app > "$9/website/app.mjs"
echo 'export const edition = "development";' > "$9/website/site-edition.mjs"
printf '{"edition":"development","commit":"%040d"}' "$3" > "$9/preview-info.json"
if [[ $3 == 13 ]]; then echo '{}' > "$9/preview-info.json"; fi
""")
            gh.chmod(0o700)
            opts = dict(cwd=root, env=dict(os.environ, TERJE_PREVIEW_ROOT=tmp,
                                           PATH=tmp + os.pathsep + os.environ["PATH"]))
            command = ["bash", str(SYNC)]
            latest = root / "latest"
            current = root / "current"

            def publish(run):
                valid = dict(id=int(run), event="push", head_branch="main",
                             head_repository={"full_name": "khthorse/TerjeModsWiki"})
                latest.write_text(json.dumps({"workflow_runs": [
                    dict(valid, id=90, event="pull_request"),
                    dict(valid, id=91, head_branch="release"),
                    dict(valid, id=92, head_repository={"full_name": "fork/wiki"}),
                    valid,
                ]}))

            publish("11")
            with subprocess.Popen(command, **opts, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True) as first:
                self.assertEqual(first.stdout.readline().strip(), "downloading")
                publish("12")
                with subprocess.Popen(command, **opts) as second:
                    try:
                        with self.assertRaises(subprocess.TimeoutExpired):
                            second.wait(timeout=0.2)
                    finally:
                        first.communicate("resume\n", timeout=5)
                    self.assertEqual(second.wait(timeout=5), 0)
            self.assertEqual(first.returncode, 0)
            self.assertEqual(current.resolve().name, f"12-{12:040d}")
            for run in ("12", "10", "13"):
                publish(run)
                result = subprocess.run(command, **opts, timeout=5)
                self.assertEqual(result.returncode == 0, run == "12")
                self.assertEqual(current.resolve().name, f"12-{12:040d}")
