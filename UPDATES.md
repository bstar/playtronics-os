# PLAYTRONICS development updates

This is a private development feed for stock x86_64 guests. The workstation builds the software and guests pull missing store paths. No SSH server, host activation, repartitioning or new ISO is involved in routine updates.

## Publish from the repository

Run `tools/publish development`. The command exports the pinned fleet, builds the four filesystem and software combinations across four kernel channels and publishes sixteen signed system paths. To include reviewed working-tree changes to STAR/WM, first run `tools/refresh-fleet starwm`. Re-run the publisher after changes. GitHub is an upstream input for builds. The guest only contacts the development server for updates.

Run `tools/serve-updates` in a separate terminal. Leave it running while clients update. It serves only `.work/updates/public` on 127.0.0.1 port 8790. The default QEMU user network reaches that address as 10.0.2.2. Other local users and guests can read the published software. Keep this feed on a private development machine. Stop it with Ctrl+C.

## Enroll once inside a guest

Run `tools/update-instructions` on the workstation for ready-to-paste guest commands, including the older preview bootstrap. Use the exact `playtronics enroll` command printed by your trusted publisher. Compare the fingerprint on the workstation. Anyone holding the enrolled signing keys can supply code that runs as root. Only enroll a stock installation. Local system customizations are outside the four prebuilt profiles.

For previews predating the updater, use a root shell **inside the installed guest**. Replace both placeholders with the values printed on the workstation. Check the bootstrap hash before running any downloaded code.

```sh
sudo -i
curl -fsS http://10.0.2.2:8790/bootstrap -o /root/pt-update
echo 'BOOTSTRAP_SHA256  /root/pt-update' | sha256sum -c - &&
  bash /root/pt-update enroll TRUST_SHA256 &&
  bash /root/pt-update update
```

After successful staging, restart from the installed disk. From then on use the built-in command.

## Update or recover

```sh
playtronics status
playtronics check
playtronics update
```

Restart when ready. The selected profile changes at staging time. The running desktop stays on its current generation. Use `playtronics rollback` to select the preceding generation and restart. The PLAYTRONICS systemd-boot menu appears for five seconds. Use the arrow keys and Enter to start another retained generation once, even if the desktop fails. User data and mutable state are shared across generations. Boot selection does not restore them.

The original installer flake in /etc/nixos stays in place. Rebuilding it manually can return to older sources. Changes to the tree after enrollment block managed updates. Do not mix locally rebuilt systems with this feed.

## Development trust and storage

Back up `.work/updates/keys` securely before clearing build artifacts. These unencrypted development keys are local, ignored by Git and excluded from the served tree and flake. Keep both the release signing key and Nix cache key private. Use separate keys and infrastructure for any public distribution. Never publish the entire workspace.

Each profile has an atomic signed manifest. The client checks its signature, profile, age and last accepted release before fetching a Nix closure with signature checks enabled. Re-publish at least weekly for active testing. Keep clocks synchronized. Transport is local HTTP and provides no confidentiality. Retained cache entries and generations consume space. No automatic deletion is configured.

## Private Cloudflare development feed

Run `tools/publish development && tools/sync-r2` on the publisher. Only the signed profiles and their reachable cache objects, trust file and bootstrap go to the private `playtronics-development` bucket. Archives upload before cache metadata and manifests. Each profile switches separately. Run `tools/sync-r2` again after interruption to skip completed objects. Old objects remain and consume storage. Monitor R2 storage, requests and Worker usage. The local server can stay off for HTTPS clients.

Run `tools/update-instructions --r2` on the publisher. Transfer only the read token from `.work/cf-admin/READ` privately to an authorized tester. The client stores it in a root-only netrc file. Never paste it into a command line or include it in an ISO. Switching back to loopback leaves the credential on disk. Remove `/var/lib/playtronics/updates/netrc` after switching if retiring access. Earlier releases require the verified bootstrap for cloud enrollment, including after rollback.

The Worker configuration lives in `infra/wrangler.jsonc`. Deploy only on the dedicated Playtronics account. Set Worker secrets READ and WRITE to independent 32-byte random values encoded as lowercase hex, matching mode 0600 files under `.work/cf-admin/`. Keep WRITE on the publisher. It can replace objects but cannot sign a release. Keep R2 public access disabled. Rotate READ and re-enroll all testers if one loses access. This shared development credential is unsuitable for public distribution.

## Other mirrors and local testing

A separate computer cannot use the QEMU host alias. Mirror only the contents of the public directory to a private HTTPS origin you control, preserving file names. Serve the cache before replacing manifests. Enroll with `playtronics enroll TRUST_SHA256 https://updates.example.org/private` using your actual origin. This path requires separate network and hardware qualification.

For the QEMU upgrade test, preserve an older, distinct ISO build with `ln -sfn "$(readlink result)" result-update-base` before rebuilding. Publish the newer system, stop the normal server and run `tools/test-update.py`. It uses a test server on loopback with a deliberately altered response, installs to a fresh disk, updates, reboots and rolls back. Keep the old ISO symlink until testing finishes.

## Testing application versions

The graphical installer accepts a private development read token under Development updates. Leave it blank for offline installation. With a token, setup checks the server and pinned publisher before partitioning, then saves the credential and public keys on the target. Updates remain manual. A token grants read access to the development software. The target disk is unencrypted.

For the demo, install the preserved `PLAYTRONICS-demo-1.0.0-amd64.iso` on a fresh VM. Run `playtronics-demo` from the desktop terminal or open Playtronics Update Demo in the launcher. The original version is pink. Run `playtronics check`, then `playtronics update` and restart. The updated app shows 1.1.0 in mint green. Check the version without a GUI with `playtronics-demo --version`. Run `playtronics rollback` and restart to restore the entire previous system generation. A machine installed before the demo was introduced will return to a generation without the app.

For an automated test, run `PT_DISK_SIZE=20G tools/test-demo.py` with the 1.0 ISO at result-demo-base and the signed 1.1 feed active. The test uses a fresh guest and the local reader token. The demo version is set in distro/installed.nix. Building a new ISO from current source includes the updated version.

## Kernel channels

Stable uses the original profile manifest names. The other manifests append `-zen`, `-lts` or `-latest`. The updater verifies each signed profile and the kernel marker in the downloaded closure. Accepted versions are tracked separately by channel. The same worker read credential works for all sixteen manifests. The cache deduplicates common dependencies. Only Stable is included on the ISO.

Run `tools/sync-r2 --cache-only` to preload archives and Nix metadata without changing manifests, then `tools/sync-r2` to finish publication. In a test guest, `playtronics kernel zen` stages Performance and `playtronics kernel stable` stages Stable. Both use the same update lock, configuration guard and boot selection as ordinary updates.
