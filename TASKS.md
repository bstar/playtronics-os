# Playtronics engineering backlog

Design backlog. See [qualification](TESTING.md) for actual runs. [Design and source audit](ARCHITECTURE.md) · [Exit criteria](ROADMAP.md)

## G0 · Design decisions

- [x] Read project README, inspect sibling repositories and review upstream ISO, identity and login code.
- [ ] Confirm 26.11 baseline, Playtronics identity, diskless live scope, native STAR/WM, STAR/FLEET defaults and live-only recovery policy.
- [ ] Confirm access to the selected clean WM source. Compare tracked files with the validator recipe and record any features requiring a later commit. Never capture local edits implicitly.
- [ ] Assign release, security and licensing responsibility. Resolve WM source and asset rights before redistribution.

## G1 · Build and console

- [ ] Pin nixpkgs and WM, record Nix version and lock hashes. Verify fresh checkout evaluation with no sibling directories and no lock changes. Check the offline rebuild with a prefilled cache.
- [ ] Package the locked Rust workspace. Check source filters for .cargo, desk, fonts and build.rs. Implement deterministic build IDs downstream and test mismatches. Check loader output, help, unit tests and a headless nested Foot launch. Keep Sway test-only.
- [ ] Compose iso-image.nix with a minimal base. Audit actual boot modules, firmware licenses, volatile store overlay and writable home. Assert no SSH listener, general sudo, installer autostart or installed-profile autologin.
- [ ] Implement the constrained runner below. Boot text first, inspect generated branding, DHCP lease, DNS, journal, tty2, reboot and poweroff. Record image size, closure size, build time, boot time and idle RAM.
- [ ] Add NixOS VM tests for service and policy assertions. Separately boot the produced ISO through its actual bootloader.

- [ ] Measure each package increment and inspect runtime dependencies. Keep Foot and Sway in test closures. Verify PORT, FOLD and AMP can start without developer tools or an existing terminal.

## G2 · Native graphics

- [ ] Verify virtio DRM, render nodes, EGL/GLES, keyboard layout, cursor and input devices. Log seat status and renderer. Test software Mesa before adding a second renderer profile.
- [ ] Start the native session manually on an active VT. Check scheme, fonts, pointer clicks, focus, terminal shortcut, RUN search, shell PATH, clipboard and VT return. Save screenshot and serial log.
- [ ] Verify missing optional tools do not break startup or expose dead default launchers. Check for assumptions about /usr/bin, Omarchy, user themes and writable source trees.

## G3 · Lightweight desktop and recovery

- [ ] Package the custom Playtronics greeter and configure greetd default_session. Test live start, logout, keyboard-only use, seat handoff, failed login and crash recovery. Limit autologin to smoke tests. Seed writable XDG defaults. Check bus activation from a launched client, session teardown and restart limits. Verify no false lock indication.
- [ ] Register PORT terminal, FOLD directory and AMP audio defaults. Test desktop IDs, MIME routing, launch from RUN and absence of duplicate applications.
- [ ] Package the FOLD FileChooser adapter. Test open, save, multiple files, folder, filters, cancellation, parent window, concurrent requests, unusual filenames and sandbox grants. Check no permissions survive a cancelled request.
- [ ] Test polkit prompts, notifications, removable media with synthetic guest fixtures and audio capture, device switching and per-app volume. Check idle services after closing apps.
- [ ] Test NetworkManager panel and controlled DNS target. Repeat offline boot. Verify audio from guest application through HDA to audible output and capture a non-silent test recording in automated runs. Check starsound volume and mute.
- [ ] Kill the guest compositor, recover from tty2 and serial, relaunch and test input. Exercise graphical reboot and poweroff. Check logs for hangs and confirm QEMU exits on shutdown.
- [ ] Verify a file created in the live home disappears on a clean boot. Confirm no guest device maps to host storage.

## G4 · Candidate verification

- [ ] Run three cold KVM boots, a TCG smoke boot and a UEFI boot with fresh variable storage. Record firmware, CPU, accelerator, renderer, timings and failures. Do not silently skip unavailable profiles.
- [ ] Record three-boot median idle RAM, CPU, service count, time to desktop, closure and ISO sizes. Investigate regressions against the agreed lightweight baseline.
- [ ] Compare two clean builds on independent workers. Investigate differing store outputs, timestamps, filesystem ordering and ISO metadata. Report functional repeatability separately from byte identity.
- [ ] Publish an internal evidence record with revisions, checksums, logs, screenshots, test results, closure inventory, license review and known limitations. Scrub credentials and machine-specific information.

## Proposed developer interface

Current commands use the flake under distro and export locked sibling sources first.

```sh
tools/build
tools/vm live
tools/vm install
python3 tools/test-vm.py
```

The runner must use pinned QEMU and the same ISO derivation, print its digest and boot only that read-only optical image. Default to q35, 6 GiB RAM, four vCPUs, virtio-vga, keyboard and pointer, HDA output, serial logging and user-mode NAT with no forwards. Use fresh guest-only OVMF variables for UEFI. Constrain logs and temporary files to ignored repository paths. Refuse arbitrary QEMU arguments, host disks, shared directories, clipboard bridges, USB passthrough, bridged networking and privileged execution. Check KVM access without changing host permissions. Never invoke host activation, mount an image on the host or change host services. Run builds on an isolated builder if workstation policy requires it.

## Requests to discuss with sibling maintainers

- **FOLD and PORT** — agree on native constrained picker mode, request IDs, private selection results, parent-window handling, cancellation and accessibility. Keep portal policy and packaging here.
- **WM** — provide a fetchable release snapshot, deterministic ABI guard input, configurable trusted locker and helper paths, documented scheme defaults and readiness signal. Confirm license notices. Keep downstream patches small and tracked until agreed upstream.
- **PORT and FLUX** — clarify PORT licensing, document shell PATH inheritance, companion discovery, scene protocol versions and supported GPU fallbacks. Agree on a terminal-only smoke test without remote services.
- **CORE and clients** — publish compatibility fixtures, executable names, desktop IDs, activation flags, MIME types and optional runtime capabilities. Test mismatched protocol versions with a clear error. Preserve each project's dependency ownership.
