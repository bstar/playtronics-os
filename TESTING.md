# Preview qualification · 23 December 2026

This is an engineering build for private evaluation. The test machine is a QEMU/KVM q35 guest with 4 vCPUs, 6 GiB RAM, virtio VGA, virtio networking, emulated HDA, UEFI and an optional fresh 32 GiB virtio drive. No physical disk, bridged network, GPU passthrough or host shared directory is used. Follow the [build and VM guide](README.md).

## Scope

- The stable pin is 1fbe61b5b2777efca71359c92e61e1a638760997. PORT alone takes libghostty-vt from the separately locked 1e69be93f906 source because the 26.11 library lacks required symbols. CORE versions stay private to the applications. Inputs require access to eight sibling Git histories. This is a locked source recipe. Independent byte reproduction is pending.
- The installed closure measured about 6.2 GiB in the preview series. Firmware is intentionally broad. No full desktop environment is installed. Keep measuring memory, duplicate libraries, fonts and firmware before claiming a size or performance advantage.
- The greeter uses greetd and PAM with a Playtronics GTK 3 Wayland client under Cage. The live dock launches a GTK 3 Wayland installer. The console fallback selects ext4 Desktop. The owner account is a local administrator. The live user has no password and has narrow installer access. The installed profile does not import the live module. The installed account and boot layout are fixed in this preview.
- The portal uses a downstream FOLD key handler and a patched termfilechooser backend. Ctrl+Enter confirms the highlighted file or marked files, the active directory or an unused suggested save name. Escape cancels. This is an early integration with full FOLD controls. No claim of sandbox isolation, complete filters, overwrite UI, unrestricted filename handling, remote selection or support for every toolkit. Test with disposable files.
- Native screen locking, suspend security, production update delivery, encrypted storage, public release signing, source redistribution clearance and recovery after interrupted installation remain open. An interrupted install can leave a partitioned disk that the installer will refuse. There is no automatic wipe or repair path.

## AMD mini PC gate

The image includes AMD microcode, amdgpu, Mesa, redistributable firmware, NVMe, SATA, USB and Ethernet/Wi-Fi infrastructure. Virtual graphics and HDA provide no proof of the actual machine's display, firmware or audio compatibility.

Before a physical installation, identify the exact mini PC model, APU, wireless chipset and storage. Back up independently and disconnect all other drives. Use only a dedicated blank internal drive. First test live boot from verified USB media with x86_64 UEFI and Secure Boot off. Verify native display and refresh rate, keyboard, pointer, wired and wireless networking, analog and HDMI audio, thermal behavior, VT recovery, shutdown and reboot. Stop if a critical device fails. No physical test has been performed. The installer does not support preserving Windows, dual boot or partition reuse. It writes the UEFI fallback boot path without modifying firmware variables.

## Recheck

Run `python3 tools/test-boot.py`, `python3 -B -m unittest discover -s tests`, `python3 tools/test-vm.py`, `python3 tools/test-setup.py` and `python3 tools/test-recovery.py`. Each VM test creates a private directory under .work. Keep screenshots, serial output and sound locally. Headless QEMU's WAV driver is output-only and logs an expected unavailable microphone warning. The test checks PCM samples after the WAV header. Microphone and physical speaker tests remain separate.

## Playtronics Industries branding

SHA-256 `0014cacb9490443354d4402106c9c290c68e097a30e21a7ef735f4ed40401fb9`. QEMU captures show the two-line mark on the [UEFI menu](evidence/industries-boot.png), [splash](evidence/industries-splash.png), [live greeter](evidence/industries-greeter.png), [installer](evidence/industries-setup.png), [installed menu](evidence/industries-installed-menu.png) and [owner sign-in](evidence/industries-installed-greeter.png). The wizard exercised Btrfs Developer on a blank virtual disk. The desktop menu and OS identifier retain the short product name.

## Visible generation menu (previous)

SHA-256 `0f9436ef065fbcbb4b7b46f54b25ade2e98b46a47fed053f9638247d25249a0b`. In disposable UEFI guests, a [fresh installation](evidence/first-boot.png) and a signed upgrade from the systemd-boot preview both displayed the menu automatically, counted down from five seconds and reached sign-in. The [upgraded menu](evidence/generations.png) showed two generations. Selecting the [earlier entry](evidence/previous-generation.png) booted generation 1 while leaving generation 2 selected for subsequent boots. A separate permanent rollback test verified generation 1 as the running system after reboot. The migration keeps GRUB when the selected closure predates GRUB. Boot tests used ext4 Desktop. Physical firmware and other profiles still need qualification.

## Development updater image (previous)

SHA-256 `f7931ebf5b23bdc8a3eae87ddf50d1e77baaccfb9ee3ba24358d178f208c7c91`. The local [update guide](UPDATES.md) describes enrollment, publication and recovery. All four profiles were built and signed. The guest upgrade test covers ext4 Desktop.

A disposable guest installed from the previous ISO rejected an altered manifest without changing its system profile. The valid release transferred 13 compressed archives totaling 693,176 bytes, excluding metadata. It staged a new boot entry while the original system kept running. After reboot, the updater recognized the new system as current. Rollback and a second reboot restored the original store path. A sentinel file in the owner's home survived both boots. This measures this particular release delta only.

A fresh installation from the updater ISO passed `tools/test-enrollment.py`. It refused an incorrect trust fingerprint, enrolled with the correct fingerprint, recognized its current release and blocked updates after a local configuration change. Removing the test change restored the normal check.

## Previous live image

SHA-256 `f6145cd026cb232378dd05d3a2347e1ade93457b6fe46bd180eaa9327d654bc3`. The STAR/WM snapshot includes uncommitted changes on top of `af16882`. Its binary patch hash is recorded in `distro/fleet-version`. Check the ISO with `sha256sum -c SHA256SUMS`.

- `tools/test-campfire.py` verified the guest's STAR/WM patch hash and the disabled launch command. The [clock menu](evidence/live-modules.png) enabled the [reader](evidence/live-reader.png). Switching it off restored the original panel.
- The [live desktop](evidence/live-default.png) pins TERM, FOLD and INSTALL. The [appearance menu](evidence/live-fireflies.png) shows Rainbow and Full chart, and [Setup](evidence/live-setup.png) has the STAR/WM header. The wizard test checked AMP availability and the saved theme after switching patterns.
- `tools/test-setup.py` completed a Btrfs Developer installation, booted from the disposable disk and signed in. The [installed desktop](evidence/installed-defaults.png) had AMP in place of INSTALL, Campfire off and all 160 workspace entries set to Arcade, Rainbow and Full chart.

## Arcade-first image (previous)

SHA-256 `ef63ff4ed317c7f85a8fac703db0cd29ab1c053236617ed60810b778d0ae8a57`. Verified the live graphical greeter, first-position Arcade selection, switching to Survey and back to Arcade, Plum accent and clean poweroff in QEMU. The menu and the pattern command use the same ordering. Only display order changed since the complete qualification below.

## Previous full qualification

SHA-256 `f81180bbe75022e6921f26b6eb64602b4cac7c4fa8695b75345755cc83cfe922`.

| Test | Result |
|---|---|
| Visual boot | QEMU frame checks found all eleven wordmark colors and the expected surfaces in the [UEFI menu](evidence/boot.png), [Plymouth splash](evidence/splash.png) and [live greeter](evidence/greeter.png). The [installed greeter](evidence/sign-in.png) uses PAM through greetd. Holding Space exposed the [installed recovery menu](evidence/recovery-menu.png) with a single generation. Multiple-generation rollback and legacy BIOS artwork remain untested. |
| UEFI boot and recovery | Live greeter reached, tty2 entered, STAR/WM killed deliberately in guest, returned to greeter, desktop restarted. Ctrl+Alt+Delete from tty2 rebooted the live image. Volatile marker was gone. |
| Native desktop | STAR/WM drove virtio display with software rendering. Fresh profiles loaded [Arcade](evidence/desktop.png). Wayland commands opened [graphical FOLD](evidence/fold.png) and [native AMP](evidence/amp.png). Super+Return opened [PORT](evidence/terminal.png). |
| Networking | NetworkManager acquired a virtual Ethernet connection, default route and external DNS response on live and installed systems. |
| Audio | PipeWire and WirePlumber exposed HDA. ALSA default speaker test produced non-silent samples in QEMU WAV captures before and after installation. |
| [FOLD picker](evidence/picker.png) | D-Bus implementation interface returned the selected local file URI and response 1 on Escape on both systems. In an earlier preview, separately verified SaveFile produced a percent-encoded URI for a proposed name containing a space. No destination file was created by the chooser. Browser and sandbox front ends still need testing. |
| Desktop identity | STAR/WM reported Plum with Arcade at first login. Both the legacy graphite accent command and Tangelo selected Tangelo while retaining the Graphite surface variant. The installer had the org.playtronics.Setup application ID and a compositor-drawn header. |
| Graphical setup | [Setup](evidence/setup.png) selected Btrfs Developer. [Review](evidence/review.png) preserved settings across Back. Empty confirmation left the disk blank. [Progress](evidence/progress.png) reached [completion](evidence/finished.png). Booted without media and verified owner login, Btrfs root, Git, GCC, nixos-rebuild, matching configuration import, lock file and no installer commands on PATH. |
| Desktop fallback | Booted the bundled system on a fresh 32 GiB virtual drive after removing optical media. Verified owner password login, ext4 root on vda2, absence of live marker, working desktop and ACPI poweroff. VM networking was available. A disconnected install has not been independently tested. |

PORT passed 53 tests with one ignored. WM packaging verifies dynamic loading and top-level help, with upstream Cargo tests disabled in that recipe. The VM test checks the FOLD graphical server and AMP native process and saves screenshots. The VM uses software rendering and may log unsupported acceleration probes. The RUN screenshot is from the earlier preview.

The generated Btrfs Developer import was also evaluated in a fresh local copy of the flake. Its system output matched the prebuilt target. All four variants were built. Only ext4 Desktop and Btrfs Developer were installed in this run. Editing settings after installation, offline rebuilds and physical storage compatibility remain unqualified.

## systemd-boot preview

The UEFI [live menu](evidence/systemd-live.png), Plymouth and greeter passed tools/test-boot.py on ISO 60b520345f2ed61f373f1b3dbb00eadabe222fa9556f7d03ddb68271d9685289. The initial palette build also passed fresh installation on a 20 GiB ext4 guest. The final label revision passed tools/test-loader.py from the earlier 1.0 demo ISO with the signed local feed. The guest booted the [new generation](evidence/systemd-generations.png), then booted its original generation after rollback. Both boots reported systemd-boot. The migration test requires result-demo-base and the loopback server. Firmware colors and USB boot remain unverified on physical hardware.

## Personal setup preview

ISO 6711b14276a42e1e2238756780cd760041406f1793e3f3d46d59769717714874 passed the graphical installer test on a fresh 32 GiB QEMU disk. It used [account setup](evidence/personal-account.png), [Experience](evidence/personal-experience.png) and [Review](evidence/personal-review.png) to create alex on arcade, select Btrfs Developer with Campfire, exercise Back and invalid confirmation, then verify graphical sign-in and desktop defaults.

With an earlier personalized ISO at result-personal-base and a loopback publisher serving a distinct newer build, tools/test-personal.py checked a 20 GiB ext4 Desktop installation. The account, full name, hostname, locale, keyboard configuration, time zone and administrative access survived an update and rollback. tools/test-loader.py verified that the legacy owner account remained usable across migration and rollback. Tests used virtual hardware. Non-US physical keyboard behavior and DHCP time zone discovery still need qualification.

## Optimization preview

[Optimization in the live VM](evidence/optimization.png) was captured from ISO `af15af7c`. The basic, VirGL and Venus graphics tests passed, including clean shutdown. The Venus guest selected the AMD Radeon 8060S via RADV for both a Wayland Vulkan cube and a Gamescope FSR run with an X11 cube. The basic test checked the STAR/WM window header. Headless QEMU reported no microphone input. These smoke tests do not establish native gaming throughput, audio latency, Steam compatibility or GPU sensor coverage. See [the test commands](OPTIMIZATION.md).

A separate installed VM using the preceding preview completed Stable → Zen → LTS → Experimental → rollback to LTS → Stable. Each boot checked the kernel profile, matching module directory and signed update status. The switch test exercised the command line. Graphical password entry and physical AMD hardware remain manual checks.

### Fleet preview 6f00314d

The ISO with SHA-256 `6f00314defb93f709a4714fe2e006d6ec1bd34c032f837fdc4d400f1f49e3fba` passed the live QEMU checks in `tools/test-ribbon.py`, `tools/test-panels.py`, `tools/test-campfire.py` and `tools/test-graphics.py`. Mail, Messages, CORD, WhatsApp, Weather, Apple Music and X opened from the panel controls. See the [Mail connection screen](evidence/fleet-mail.png). These checks cover opening the panels. They do not verify real account sign-in, music playback, microphone input or a paired Messages relay.

A separate install on a disposable 20 GiB virtual disk booted successfully. The installed fleet manifest matched the repository byte for byte. All seven panel commands and staramp-native resolved on the installed system.
