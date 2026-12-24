# Playtronics architecture proposal

Design baseline · 2026-12-23 · [Delivery gates](ROADMAP.md) · [Engineering backlog](TASKS.md)

**First product test:** boot a diskless x86_64 VM directly into the Playtronics scheme, open a terminal through STAR/WM, use the network and speakers, recover from a compositor failure and shut down. No host configuration changes. See [testing](TESTING.md) for implementation status. The preview now also targets an offline UEFI installation in a disposable VM.

## Decisions for review

1. Own one system flake and release manifest here. Compose upstream NixOS modules and packages. Keep STAR applications independently versioned. Take downstream packaging fixes here and discuss interface changes with owners before touching their trees.
2. Build a small live system directly on the upstream ISO module. Own login, recovery and branding explicitly. Avoid importing an entire installer profile with its own user, passwordless sudo and SSH policy. The tradeoff is responsibility for the kernel modules, firmware, console and live defaults normally supplied by those profiles.
3. Use STAR/PORT as the default terminal and native viewer. Keep Foot in the diagnostic test environment only. Require a real KMS session and a usable PORT shell before accepting the desktop.
4. Ship the first candidate internally only. Use a separate installed profile and only fresh virtual disks. No real credentials, remote access, host integration or security claims about screen locking.

## Lightweight desktop contract

Build one small desktop with one default per role. The sibling starfleet repository (d8a8de7) is a family website. The native integration plan lives in starwm/docs/fleet-native/README.md. It assigns scene and input primitives to CORE, presentation to PORT, window management to WM and application state to each controller. Treat that as a direction and test the pinned implementations.

| User action | Default | Loading policy |
|---|---|---|
| Sign in or return after logout | Playtronics greeter | Runs only at the login screen |
| Open terminal | STAR/PORT | Start on request, preserve system shell environment |
| Browse folders, open or save files | STAR/FOLD through PORT | Register inode/directory and desktop entry. Activate picker separately on demand |
| Play supported audio files | STAR/AMP | Register tested audio MIME types. No login scan |
| Open development workspace | STAR/FLUX | Default for the developer profile. Keep SDKs and agent tools out of base |
| Messaging and Discord | STAR/MESSAGES and STAR/CORD | Optional account integrations, no background login |

Ship WM, PORT, FOLD and AMP in the standard desktop. Keep the console image and diagnostic tools as CI outputs. Never install a second desktop, display manager, file manager, audio server or terminal for convenience. Allow necessary toolkit libraries. Avoid permanent indexers, remote brokers, update polling per app and startup services without a named consumer.

**Measure the cost.** Record incremental compressed ISO bytes and deduplicated closure bytes for base, WM, PORT, FOLD and AMP. Compare idle memory (MemTotal minus MemAvailable), CPU, process list, enabled services and first usable frame on the same 2-vCPU, 4-GiB VM after 60 seconds idle. Use medians of three boots per renderer. Establish targets from the first working measurements. Proposed review trigger is 10% growth in any size, memory or startup metric, plus review of every new always-on service. Track firmware separately. Inspect duplicate FFmpeg, Mesa, Rust runtimes and developer toolchains before cutting hardware or accessibility support.

### Desktop infrastructure

- **Greeter.** Keep greetd and PAM responsible for login. Run the Playtronics GTK client under Cage with a dedicated greeter account. It uses greetd IPC, then exits before STAR/WM takes the seat. Prefer shared STAR visuals without starting the full fleet. Verify compositor exit and seat release before starting WM. Support keyboard navigation, readable errors, layout selection, scaling and power actions. Never log credentials or load user-controlled themes before authentication. The live image offers “Start Playtronics” without a password and a recovery action. Keep one-shot autologin in the automated smoke profile only. Installed login and in-session locking have separate trust boundaries.
- **File selection.** Route the [FileChooser backend](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.impl.portal.FileChooser.html) through [playtronics-portals.conf](https://flatpak.github.io/xdg-desktop-portal/docs/portals.conf.html). The OS packages a D-Bus activated adapter. FOLD needs a constrained native selection mode with a structured private result channel. Its README lists shell picker output as future work. No suitable portal contract was verified. Support OpenFile, SaveFile and SaveFiles, folders, multiple selections, filters, choices, overwrite confirmation, parent focus and cancellation. Pass selected local URIs back through the portal broker for sandbox grants. Never parse terminal text or interpolate filenames into shell commands. Keep remote locations out until export semantics are designed. Test GTK, Qt, browser uploads and sandboxed clients. Applications with private dialogs can bypass portals. Choosing which app opens a file is a separate MIME and AppChooser function.
- **Sound.** One PipeWire graph with WirePlumber policy, ALSA and Pulse clients, RTKit, and STAR/WM controls. Start user components via sockets where supported. No parallel PulseAudio daemon. Test playback, capture, per-app volume, mute, device hotplug and default-device recovery. Load Bluetooth support with its hardware profile. Keep JACK compatibility and low-latency tuning in the creative profile.
- **Shared services.** Include system and user D-Bus, logind, polkit with one lightweight authentication agent, NetworkManager, certificate roots, time sync, XDG user directories, MIME database, fonts, icons and keyboard data. Use WM notifications. Activate removable storage through UDisks on request with explicit user consent. Provide secret storage before account apps and accessibility services on demand. Keep portal backends selected per interface. Screen sharing requires separate WM cooperation.

### Boot presentation

The live installer sets the application ID `org.playtronics.Setup` and leaves the title bar to STAR/WM. The distribution package extends its existing GTK framing rule for this ID. The Plum accent is #FF92D6. The Tangelo accent retains the previous orange #FF7A1A. Stored Graphite variant settings are independent of the legacy accent name.

The Playtronics Industries wordmark uses STAR/WM’s eleven menu colors above a letter-spaced silver INDUSTRIES line. Both lines use vector paths so early boot needs no font for the logo. Playtronics remains the OS name and the compact desktop mark. The distribution builds raster assets from the vectors in `distro/brand` with pinned librsvg. Both the live UEFI image and installed systems use systemd-boot. The EFI binary builds from pinned systemd with upstream color settings and a small text renderer patch for the multicolor wordmark. Firmware determines the exact colors. Plymouth uses the original artwork during startup and shutdown. The graphical greeter and setup use Arcade motifs. The five-second installed menu exposes up to five generations. The NixOS systemd-boot module manages entries without firmware variable writes. The fallback EFI path and the systemd path receive the same binary. The live ISO retains Syslinux for legacy BIOS boot. Installation requires UEFI.

The greeter runs under Cage with software rendering and VT switching. The desktop starts separately through the usual STAR/WM session. For diagnostics inside a guest, use `journalctl -b -t playtronics-greeter` or `journalctl -b -t playtronics-desktop`. The current greeter supports the preview’s live account and single-password owner flow. Additional PAM challenges and multi-user selection require separate UI work.

## Proposed tree

Long-term layout. The current flake lives under distro and uses tools/sources for private inputs.

```text
flake.nix, flake.lock       input graph, outputs, checks and pinned developer tools
images/live-x86_64.nix      compose upstream ISO module, product and live profiles
modules/product.nix         product options, identity and upstream compatibility
modules/base.nix            kernel, firmware, networking, audio and security
modules/desktop.nix         graphics, session, applications and XDG defaults
modules/live.nix            volatile user, greeter, serial and recovery
modules/fleet.nix           app roles, MIME defaults and feature profiles
modules/portals.nix         interface routing and D-Bus activation
packages/playtronics/       greeter and FOLD portal adapter packaging
packages/starwm/            derivation, patches, helper scripts and notices
packages/default.nix        callPackage set, exported as a small overlay if needed
assets/                     approved artwork, provenance and licenses
tests/                      package probes, NixOS service tests and actual ISO boots
tools/                      constrained QEMU runner and evidence capture
releases/                   manifest schema, promotion policy and release records
```

The preview exports `nixosConfigurations.image` for live media and `nixosConfigurations.playtronics` for the installed system. Both use `distro/desktop.nix`. Only `live.nix` adds setup, its privileged helper, the live account and the INSTALL dock action. The four modules under `distro/profiles` pair ext4 or Btrfs with Desktop or Developer. They share the UEFI layout and installed policy in `installed.nix`.

Setup runs unprivileged. The helper accepts only known profile names and checks the chosen drive again against its kernel disk sequence before writing. It installs a prebuilt closure and copies the pinned flake with the matching profile import into `/etc/nixos/configuration.nix`. No Nix expression supplied by the GUI runs as root. The owner password stays out of the store. The live session can authorize destructive operations on blank disks, so never use it as a trusted multiuser system. A confirmation is a human error check, not a security boundary.

Prebuilding keeps a small set of choices testable offline. Adding more independent settings multiplies the target count. Before expanding the wizard, separate settings that can safely apply at first boot from settings that actually change the system closure.

## Pinning and identity

The [26.11 channel revision](https://channels.nixos.org/nixos-26.11/git-revision) observed during review was [1fbe61b5b2777efca71359c92e61e1a638760997](https://github.com/NixOS/nixpkgs/tree/1fbe61b5b2777efca71359c92e61e1a638760997). Its [version file](https://github.com/NixOS/nixpkgs/blob/1fbe61b5b2777efca71359c92e61e1a638760997/lib/.version) identifies 26.11. Use this as the initial stable evaluation candidate. Recheck support and security fixes before freezing. Track the supported stable branch for reviewed updates, commit exact revisions and hashes in [flake.lock](https://nix.dev/manual/nix/stable/command-ref/new-cli/nix3-flake.html), and prohibit lock writes in CI. Record the builder Nix version and system. No channel lookup, sibling path, registry alias, mutable download or developer home at build time. Keep unstable experiments isolated until justified by a failing test.

Start with STAR/WM commit `af16882a1313fb15e31e0690adfe9df4cc99b9c3` as a non-flake source after verifying clean fetchability. If private, use an authenticated builder and immutable source mirror, with credentials outside the store. Preserve Cargo.lock and hash Git dependencies. A lock specifies inputs. Verify deterministic outputs separately by rebuilding on independent clean workers and comparing NAR and ISO hashes.

Use Playtronics and proposed ID `playtronics`, retain NixOS lineage in ID_LIKE and diagnostics. Test consumers that branch on ID. Centralize internal `system.nixos.distroName`, `distroId` and vendor options in one adapter. Verify generated os-release, issue, boot menu, EFI artwork, hostname, volume ID, image filename and desktop. Use `image.baseName` and a short stable volume label consistent with boot discovery. Keep product version in a dedicated release record and About UI. Preserve upstream release semantics and set system.stateVersion once per installation baseline. Never bump it automatically with product updates.

### Upstream evidence

- The [NixOS manual](https://nixos.org/manual/nixos/stable/) describes ISO builds, VM tests and generation recovery. The reviewed [ISO implementation](https://github.com/NixOS/nixpkgs/blob/1fbe61b5b2777efca71359c92e61e1a638760997/nixos/modules/installer/cd-dvd/iso-image.nix) exposes the build output, boot modes and naming. Boot the final ISO separately from module tests.
- Compare [minimal CD](https://github.com/NixOS/nixpkgs/blob/nixos-26.11/nixos/modules/installer/cd-dvd/installation-cd-minimal.nix) and [installation device](https://github.com/NixOS/nixpkgs/blob/nixos-26.11/nixos/modules/profiles/installation-device.nix) when porting hardware defaults. Audit evaluated users and services on every upgrade.
- [Identity generation](https://github.com/NixOS/nixpkgs/blob/1fbe61b5b2777efca71359c92e61e1a638760997/nixos/modules/misc/version.nix) and [greetd](https://github.com/NixOS/nixpkgs/blob/1fbe61b5b2777efca71359c92e61e1a638760997/nixos/modules/services/display-managers/greetd.nix) are revision-sensitive. Test rendered files, tty ownership and restart behavior.

## Dependency and integration assessment

Local inspection of README files, Cargo manifests, locks, Nix recipes and selected runtime code. Short IDs identify HEAD. WM, PORT and FLUX had local changes. Working-tree behavior needs reconfirmation against each selected revision. No sibling changed. No starkit checkout was present. star-packages (dae0f6d) publishes Arch packages and is useful for inventory only.

| Project | Evidence and packaging consequence |
|---|---|
| starwm af16882 | Rust Smithay 0.7 workspace with desk dylib. Local default.nix, nixpkgs.nix and validator notes are untracked. Their f4a03c0 pin and install checks are reference material. A clean source will omit them and newer local assets. |
| starcore e21a671 | MIT Rust framework linked into clients. Flake includes FFmpeg, Linux ALSA and GPU libraries. Pinned crossterm fork. No shared daemon required. |
| starport d3cb04a | Wayland terminal and GPU viewer for local or SSH scenes. Local default.nix imports a separate 27.05pre snapshot. Requires libghostty-vt, bindgen, FFmpeg, ALSA, Wayland, xkbcommon, GL/Vulkan and CORE 0.28. Wrapper replaces PATH and SHELL. Test a real interactive shell and companion discovery. Remote features add SSH, waypipe and optional SCREEN/FLUX helpers. No root license or manifest license observed. |
| starflux cc4ec2d | Agent workspace with persistent terminals. CORE 0.27, native graphics, GStreamer plugins, FFmpeg and ALSA/PipeWire plugins. Review preview tools and Nix closure cost. Pin desktop-start separately when invoked by PORT. |
| starfold 3d10bc8 | CORE 0.28, default flake graphical-host, media via FFmpeg/ALSA. Test scene and asset exchange with PORT and file-manager MIME handling. Never auto-mount host filesystems. |
| staramp 3673763 | CORE 0.27 plus Git-pinned startunes, FFmpeg, ALSA and GPU variants. Test local playback, metadata, PORT viewer compatibility and device switching separately. |
| starcord 7d761ca | CORE 0.27 terminal client with optional native feature. Default flake avoids native build inputs. Review Discord client terms, token handling and branding before bundling. |
| starmessages 0e071aa | GPL-3.0-only, CORE 0.27, vendored terminal changes, FFmpeg/ALSA. Native mode launches PORT via PATH. Mac SSH bridge required for real messages. Use offline demo or cells for tests. |

CORE, FLUX, FOLD and CORD lock nixpkgs at eaad089433. AMP uses 9fbb54b33e and MESSAGES uses e713fda5ec. Those are application development baselines. Respect per-app CORE Git revisions even where version numbers coincide. Test scene protocol compatibility with a versioned producer/viewer matrix. Avoid imposing a single Rust ABI or silently rewriting lockfiles. Use [nixpkgs Rust packaging](https://nixos.org/manual/nixpkgs/stable/#rust) and scoped wrappers. Keep application-specific library paths out of the global session.

## Native session contract

- **Boot and seat.** Use upstream default kernel, reviewed redistributable firmware, virtio GPU, network, optical storage, HID and HDA support. Enable graphics with Mesa, GBM, EGL/GLES, GLVND, udev, libinput, xkbcommon with keyboard data, libseat via logind and a cursor theme. No permanent input group or root compositor. In src/session/udev.rs the renderer allocates GBM scanout buffers and creates an EGL context. Test virtio-vga with software Mesa first. If scanout fails, capture DRM formats and EGL logs and try virgl on an isolated capable builder. KVM speeds up CPU execution only. A nested window cannot certify KMS.
- **Login.** greetd owns tty1. Start the Playtronics greeter through default_session. Use PAM/logind and a real user systemd manager for the unprivileged live account. Return to the greeter on exit with restart limits. Ensure writable HOME, private XDG_RUNTIME_DIR, session bus, XDG_SESSION_TYPE=wayland, XDG_CURRENT_DESKTOP=Playtronics and system application data paths. Start the foreground command from share/wayland-sessions/starwm.desktop, `starwm session --screen`. Do not preassign WAYLAND_DISPLAY. Verify the created socket reaches clients and D-Bus/systemd activation after readiness. Test cleanup on exit.
- **Package.** Build both workspace members together with target-specific prefer-dynamic. Keep starwm, libstarwm.so, libstarwm_desk.so and matching libstd beside each other with verified RPATHs. Avoid wrappers that break executable-relative discovery. Test loader resolution in an empty environment and run the help probe. Committed build.rs uses wall-clock nanoseconds to guard hot reload. Derive a deterministic compatibility ID from the build derivation identity including toolchain, patches, flags and source. Test incompatible reload rejection. Never replace it with a shared constant. Upgrade the complete session at reboot.
- **Shell.** Seed only the disposable home with Playtronics scheme, explicit palette and `terminal = starport` in starwm/playtronics/config under XDG_CONFIG_HOME. Verify state paths and defaults against the pin. Supply a known desktop entry, shell, fontconfig, fallback fonts, icons, xdg-utils and clipboard tools. Test RUN via Super+Space and terminal shortcut. Audit default pins and autostart for unavailable commands. No imported retro artwork. Gate the desktop on FOLD file selection. Defer Xwayland and screen sharing until tested. Cover IME and assistive technology before daily use.
- **Services.** NetworkManager owns DHCP and DNS. Supply nmcli and awk for desk/src/network.rs. Firewall on, no inbound services. PipeWire with WirePlumber, ALSA and Pulse compatibility, RTKit and pactl. Package bin/starsound with its relative sound/ tree and replace hard-coded /usr/bin/python3 in the derivation. Test the panel JSON exchange separately from playback. Audit other helpers for absolute paths and optional Bluetooth or desktop-specific commands.
- **Recovery.** Keep tty2 and serial available independently of graphics. Use a local live-only recovery shell with journal access and narrowly scoped restart, reboot and poweroff actions. Test VT switching and seat reacquisition. Provide visible power actions via logind with limited local authorization. No general passwordless sudo. src/session/lock.rs expects Omarchy PAM and /usr/bin/qs. Disable or clearly mark unsupported lock actions in the prototype. Require a trusted fail-closed locker before personal data, suspend or multi-user use.

## Release and trust model

Use independent Playtronics versions, starting with 0.1.0-dev. Promote identical tested artifacts from development to testing to stable by signed manifest digest. Record OS commit, input revisions, toolchain, closure, SBOM, license bundle, ISO digest, VM evidence and known regressions. Review pins weekly and triage urgent advisories immediately. Assign a security owner, support window and end-of-life process before stable. Track upstream maintenance deadlines. Keep signing keys off general CI, separate cache and release trust, rehearse rotation and reject stale or replayed metadata.

For installed systems, stage a verified complete system closure, register a new boot generation, reboot and mark healthy after login and desktop probes. Keep a known-good generation rooted across garbage collection and provide offline boot selection. Test interrupted downloads, disk exhaustion and failed boot before automatic rollout. Activation scripts and persistent data are outside an atomic store switch. Require backward-compatible migrations, backups and explicit recovery for irreversible changes. The live ISO tests none of this persistence.

**Distribution gate:** verify redistribution rights for every selected output including embedded assets. WM declares MIT but lacks a top-level license in the inspected tree. Obtain notices and clarify PORT rights. Preserve fonts/COPYING, IBM Plex OFL and applicable Liberation notices. Review compiled retro resources, artwork, trademark clearance, firmware, codecs, patents, vendored code and GPL corresponding source obligations. Exclude uncleared components from public builds. Reassess proprietary drivers and gaming clients separately. Do not enable blanket unfree acceptance.

## Local identity and regional settings

The signed profiles define service accounts, available locales, boot behavior and desktop software. Setup creates the administrator on the target through the mutable local account database and records the login name in /etc/playtronics-account. No personal values go into the flake, publisher or Nix store. greetd authenticates that account through PAM. Older installations without the selector use owner. Migration releases owner from the pinned NixOS declarative user registry before account reconciliation to preserve the existing password and groups. Recheck that registry format and the migration test at each nixpkgs upgrade.

NixOS leaves /etc/hostname, /etc/locale.conf, /etc/localtime and /etc/vconsole.conf locally managed. The greeter and desktop inherit the configured keyboard and locale. Campfire is a first-session preference. Its contents are already bundled. The installer reads the live zone when configured, otherwise suggests UTC. It makes no geolocation request. Locale support depends on the application. Setup itself is in English.

The update client checks the incoming service account names against the selected login before switching the system profile. A generation rollback changes the software while preserving the local account, home directory and regional settings.
