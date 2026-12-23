# Development, preview and release

- Worker PRs target `main`. GitHub Actions validates main and release PRs/pushes.
- Successful main pushes (and manual main builds) generate the labeled, isolated `terjemods-preview` artifact. They do not deploy GitHub Pages.
- The `release` branch alone deploys the public GitHub Pages site automatically after tests. Use a reviewed main-to-release PR and preserve history. Configure the github-pages environment deployment branch restriction to release only. Do not require a second manual approval for routine releases.
- The iMac downloads the artifact from the most recent successful main workflow run using `tools/preview/sync-preview.sh`. It validates the edition/commit metadata and atomically replaces a relative current symlink only after the complete download. Serve the current directory read-only with Caddy on LAN/Tailscale. The host does not build or execute worker source code and needs no Git SHA-256 checkout. Use a dedicated read-only credential (Actions: read, limited to this repository); never store credentials in Git.
- Preview storage is namespaced separately for current character, planner and view preferences; the stable keys remain unchanged. Preview pages use noindex and a visible development label; noindex is not access control. Do not expose preview through public ingress.
- Local builds still use `python scripts/build_site.py`. Local developers may use `python scripts/prepare_preview.py --commit "$(git rev-parse HEAD)"` after building to label the local preview.
- The sync script intentionally does not prune older builds; inspect disk usage and define retention before unattended long-term operation. A failed download leaves the last working build available. The iMac setup, Caddy routing, DNS and timer require host-side validation.
- TerjeMods calculators stay in the TerjeMods wiki. Future vanilla and map products can reuse the same structured data and models. Publication manifests and release history are follow-up work, not yet implemented.
- See [Private iMac preview notifications](preview-notify.md) for opt-in Tailscale setup, verification, fallback polling and rollback.
