# Playtronics delivery roadmap

[Architecture and audit](ARCHITECTURE.md) · [Work items](TASKS.md)

Advance on evidence. The first milestone ends at G4. No dates or public support promises until the team measures build cost and failure rates.

| Gate | Deliverable | Evidence required to advance |
|---|---|---|
| G0 · Review | Agree on stable baseline, committed WM candidate, STAR/FLEET defaults, live security boundary and product ID | Record decisions, source availability and licensing owners. Implementation is underway. See [qualification](TESTING.md). |
| G1 · Two independent proofs | Build the WM closure and a text-only branded ISO in parallel after pinning | Clean source build, loader and nested client tests. Boot the actual ISO to serial and tty2 with no disk. Check identity, read-only media, volatile writes, network, reboot and poweroff. |
| G2 · Graphics risk | Launch WM manually as the live user from a real guest VT | Active logind seat, native DRM output, visible Playtronics desktop, working keyboard and pointer, Foot launched through RUN. Capture GPU and Mesa details. Reacquire display after VT switch. |
| G3 · Desktop integration | Playtronics greeter, PORT, FOLD, AMP, audio, network panel, recovery and power controls | Start a live session from the greeter. Verify PORT shell, FOLD folder handling and portal open/save, AMP playback and return to greeter. Open, type, move and close a client. Play an audio sample, change volume, verify DHCP and DNS. Force a compositor exit and recover without reboot or a restart loop. |
| G4 · Internal preview | Rebuildable ISO, locked runner, evidence bundle and known limitations | Compare independent builds and resolve unexplained differences. Repeat cold boots with KVM, test software CPU emulation, BIOS and disposable UEFI. Verify clean shutdown, reboot and fresh state. Review idle and closure budgets, safety and notices before sharing. |

G2 uses Foot only as a disposable diagnostic client. Start the greeter and picker interface discussions at G0. If FOLD selection support is pending, label the result a graphics prototype and keep G3 open.

### When a gate fails

- No kernel output → check boot media, firmware mode, serial console and initrd storage drivers. Preserve a boot log before changing inputs.
- No seat → inspect PAM, active VT, logind session and device grants. No EGL → compare DRM driver, GBM formats, renderer and scanout support. Keep the successful text image available.
- Blank desktop with a live compositor → check dylib compatibility, fonts and scheme state. Missing client → compare direct Foot launch with launcher PATH, desktop entry and Wayland socket. A nested compositor is useful for diagnosis only.
- Audio graph present but silent → check emulated hardware, selected sink, active stream and QEMU backend. A null sink alone cannot establish audible playback.

### After the live preview

1. **Installed-system prototype in disposable VM disks (advanced into this preview).** Decide filesystem, EFI layout, encryption, recovery keys, data boundaries, hardware description and boot health policy together. Prove offline generation selection, update interruption and data recovery before building the graphical installer and onboarding workflow. Physical installation remains out of scope.
2. **Desktop alpha.** Extend the core fleet with the FLUX developer profile and optional communications clients. Provide graphical settings, software management, updates and rollback backed by narrow privileged services. Test lock, suspend, portals, keyboard-only navigation, scaling, contrast, screen readers, localization and privacy. Validate full daily workflows without Nix knowledge.
3. **Compatibility beta.** After separate authorization for dedicated lab hardware, qualify Intel and AMD graphics, then NVIDIA, multi-GPU, Wi-Fi, Bluetooth, power management and accessibility devices. Exercise creative media and development workflows. Add optional Xwayland, 32-bit graphics, Steam, Proton and Wine behind licensing and compatibility gates. Validate encrypted recovery and Secure Boot key lifecycle.
4. **Stable release.** Operate signed binary caches and staged channels, rehearse rollback and key rotation, publish source and notices, document supported devices and security response. Require upgrade testing from every supported release, recovery without network and a staffed incident process.
