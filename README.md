# PLAYTRONICS OS

A NixOS-based Linux distribution built around STAR/WM and the PLAYTRONICS desktop.

## First milestone

Boot an x86_64 live ISO in QEMU and reach a usable STAR/WM Wayland session.
Keep the host installation unchanged. Start with a disposable VM and no host disks attached.

1. Pin nixpkgs in a flake and expose a live ISO build target.
2. Review the sibling STAR/WM repository's Nix package, runtime assets and session entry point. Pin the compositor source for reproducible builds.
3. Start PLAYTRONICS in the guest with working input, graphics, networking and a recovery terminal.
4. Document the build and launch commands, then verify a clean boot, app launch and shutdown.

## Later milestones

Package the STAR apps, define a release and rollback workflow, and build a branded installer after the live environment works.

## Status

Project initialized. No bootable image has been built yet.
