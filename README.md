# Playtronics

![Playtronics Industries](evidence/industries.png)

An independent x86_64 desktop built on NixOS 26.11 with STAR/WM, STAR/PORT, STAR/FOLD, STAR/AMP, STAR/CORD and STAR/MESSAGES. AMD integrated graphics and UEFI are the first hardware target. NVIDIA is deferred.

[Optimization, kernel choices and accelerated QEMU graphics](OPTIMIZATION.md)

**Engineering preview. Do not install on a machine containing data.** Use disposable guests until the [qualification record](TESTING.md) is complete. The [development update channel](UPDATES.md) is for stock VM profiles. Dual boot, encryption, Secure Boot, a trusted screen lock and production updates remain open.

## Build

From this repository on x86_64 Linux with Nix, Git, Bash, GNU tar and sed available, run

```sh
tools/build
python3 -B -m unittest discover -s tests
```

The builder exports the exact commits in sources.lock from local sibling Git object databases, then patches only the ignored distro/sources snapshots. Obtain those repositories and commits first. The versioned patches for WM and PORT capture their selected working-tree sources, including added files and deletions. Normal builds reuse the captured snapshot. To refresh just STAR/WM, run `tools/refresh-fleet starwm` followed by `tools/build`. Run `tools/build --latest` to deliberately refresh from the sibling checkouts and rebuild. This changes sources.lock, distro/fleet-version and the compressed patches here. Inspect a patch with `gzip -dc patches/starwm.patch.gz | git apply --stat`. FOLD and AMP use committed revisions. CORE follows each application's own dependency lock. Inside the VM, `cat /etc/playtronics/fleet-version` shows the exact base commits and patch hashes. A running VM continues to use its original media until relaunched. The flake lives under distro to exclude guest disks and logs. First builds need network access for upstream sources and cache downloads. Build output is result/iso/playtronics-amd64-preview.iso. Never activate this configuration on the development host.

## Startup and recovery

The [systemd-boot UEFI live menu](evidence/systemd-live.png) starts Playtronics automatically. The PLAYTRONICS INDUSTRIES wordmark appears on the boot menu, splash, Arcade sign-in screen and installer. The operating system is named Playtronics. Press Enter or choose **Start PLAYTRONICS Live** to try the live session. Installation requires a separate confirmation.

Installed systems show the [PLAYTRONICS generation menu](evidence/systemd-generations.png) for five seconds on every normal boot. Press Enter to start immediately or use the arrow keys to select another generation. A fresh install has [one entry](evidence/systemd-first.png). The menu normally lists up to five generations. Selecting an older one affects only that boot and leaves personal files alone. Ctrl+Alt+F2 opens the recovery console and Ctrl+Alt+F1 returns to the graphical session.

## Exercise the image

```sh
tools/vm live
tools/vm install
# After shutdown, use the exact guest path printed by the install run
tools/vm boot .work/guest.XXXXXXXX
```

Use one command at a time. On STAR/WM the interactive viewer requests 1920 × 1080 and uses SDL over the session’s XWayland display for native title-bar controls. If the calling shell lacks the correct DISPLAY, set PT_XDISPLAY to the active XWayland display for this command only. This has no effect on the guest compositor. KVM, an accessible /dev/kvm and a graphical session with PipeWire are required for interactive tests. Live has no target disk. Install adds a new private 32 GiB virtual drive. Boot reuses that guest without optical media. Only use directories freshly created by this runner. HEADLESS=1 selects serial and monitor sockets with WAV capture. Run `python3 tools/test-vm.py` for the automated guest journey. Guest storage and logs under .work may contain personal information. Use synthetic data only.

Arcade appears first in the pattern menu. The installer and fresh accounts use Arcade, Plum, solid Rainbow borders at 40% opacity and Full chart Fireflies on every workspace. The orange accent is called Tangelo. Older graphite accent preferences map to Tangelo, while Graphite remains the dark surface variant. The live dock pins TERM, FOLD and INSTALL. AMP remains available from the launcher. Installed accounts get AMP in place of INSTALL. Bare `starfold` and `staramp` use those graphical defaults in Wayland. Recovery consoles retain the terminal interfaces. Existing desktop preferences are preserved.

Campfire ships with its offline stories and starts disabled in live and installed profiles. Click the clock, then **This Display → Campfire** to add the reader to the panel. Repeat to remove it. The choice is saved per display for each account. Image builders can set `playtronics.modules.campfire.enable = true;` to opt new profiles in. Run `tools/test-campfire.py` to exercise the switch in QEMU.

## Side panels

Fresh accounts get Mail, Messages, CORD and WhatsApp on the left, with Weather, Apple Music and X on the right. Installed profiles also have AMP on the right. Click an icon in the footer or run `starwm msg dock toggle starweather`. See `starwm msg dock list --json` for registration, visibility and unread state. The desktop keeps existing dock files intact. The initial rows and launch commands are in [panel-defaults](distro/panel-defaults).

The web panels share a packaged Chromium executable and use separate profiles. Apple Music playback requires protected media support. No credentials, linked devices, VPN profiles or proprietary DRM components are supplied. Messages requires a configured Mac relay. Account services require network access. Developer installs also include STAR/FLUX and STAR/SCREEN.

## Install in a disposable VM

1. Run `tools/vm install` and keep the printed guest directory. Press Enter at the greeter. Choose **INSTALL** in the dock or run `playtronics-setup` on the live desktop.
2. Choose the installed language, keyboard and time zone. The live session keeps its current keyboard during setup. Enter your local username and password. Full name is optional. Review the generated computer name and edit it as needed.
3. Verify the blank 32 GiB virtual drive **/dev/vda**. Stop if the size or device differs. Diskless live mode has no eligible target.
4. Keep **ext4** and **Desktop** for the smallest standard setup. Btrfs adds transparent Zstandard compression. Both file systems support rollback to previous NixOS generations. Those generations do not restore documents or application data. This preview does not schedule Btrfs snapshots. Keep independent backups. Developer adds Git, Make and GCC. Both include the graphical STAR desktop, networking, audio and firmware.
5. Optionally enable Campfire or enter a development read token. Review the drive, software and storage layout. Use Back to make changes. Only after verifying the target, type the requested confirmation and choose **Install system**.
6. Wait for completion. Shut down the guest, then use `tools/vm boot .work/guest.XXXXXXXX` with its actual directory. Sign in with your chosen username. Ctrl+Alt+F2 opens the recovery console.

Setup creates GPT, a 1 GiB EFI system partition and an unencrypted root partition using the remaining drive. Only blank internal drives of at least 20 GiB are eligible. The safety checks cannot detect every form of data. There is no dual boot, partition reuse or automatic recovery from interrupted formatting. The console fallback inside the live guest is `sudo playtronics-install` and uses ext4 Desktop with the legacy `owner` login.

## How the configurator works

The ISO contains four prebuilt configurations sharing a common Nix store. Setup selects a fixed system closure and copies the locked flake, STAR source snapshots and matching profile under `/etc/nixos`. The password goes to the installed account through standard input and stays out of the Nix configuration. The installed system contains neither the setup application nor the live sudo rule.

The initial configuration imports one file in `profiles/`. Storage and software choices are declarative. Advanced users can add modules in `/etc/nixos/configuration.nix` and build the `playtronics` output using the included rebuild tool. Later rebuilds may require network access for pinned inputs. Changing a file-system declaration does not convert a disk. Keep the existing root type and boot layout. This preview uses a fixed owner account, hostname and US keyboard defaults.

Run `python3 tools/test-setup.py` to exercise keyboard navigation, confirmation, Btrfs installation and developer tools on a private virtual disk. The separate `tools/test-vm.py` journey covers the console fallback and ext4 desktop.

See [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md) and [tasks](TASKS.md) for design goals beyond the preview.

### STAR/FLUX packaging

The Developer profile applies `distro/starflux-preview.patch` during the package build. It restores the Android preview inputs matching the existing verified source manifest. Remove this workaround when STAR/FLUX updates the inputs and verification data together and the preview tests pass without the patch.
