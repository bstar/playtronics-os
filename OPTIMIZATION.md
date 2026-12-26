# Optimization

Open **Optimization** in the PLAYTRONICS launcher. Gaming settings apply to the next game started with the wrapper. Nothing changes on the host. The live session can test graphics and gaming preferences. Its preferences disappear at shutdown.

## Gaming

Save your choices and use `pt-game PROGRAM [ARGUMENTS...]` or paste `pt-game %command%` into an individual game's Steam launch options on a compatible native Steam installation. The ISO doesn't include Steam or Proton. Sandboxed launchers may not see host commands. Reset restores pass-through launching.

- GameMode requests temporary tuning while the game runs. The installed system lets active local administrators request the CPU governor helper. A virtual CPU may have no adjustable governor.
- MangoHud provides frame timing and an optional FPS limit. GPU telemetry depends on driver access. In Gamescope sessions the overlay uses mangoapp and the requested frame rate sets nested refresh.
- FSR and NIS use Gamescope to present a two-thirds-resolution source at the chosen output size. Integer scaling uses half width and height with nearest-neighbor sampling. Fullscreen enables Gamescope even at native resolution. Choose a matching resolution in the game.
- Use **Graphics** to check the renderers and launch a short Vulkan cube test. A listed llvmpipe device is a CPU fallback. Its presence alongside a GPU does not identify which renderer a specific game selected.

Preferences live in `~/.config/playtronics/gaming.json`. No shell evaluates game arguments. No system-wide overclock, undervolt, CPU pinning, mitigation change or kernel parameter is applied.

## Kernel selection

The ISO uses Stable. On an installed machine [enroll in development updates](UPDATES.md), select a kernel, and choose **Stage kernel**. Authenticate with the local administrator password and restart after staging completes. No local kernel build is required. The choices use the following pinned nixpkgs packages.

| Option | Package | Purpose |
| --- | --- | --- |
| Stable | linuxPackages | Default NixOS branch |
| Performance | linuxPackages_zen | Zen desktop scheduler and responsiveness tuning |
| LTS | linuxPackages_6_12 | Older maintenance branch, potentially missing support for new devices |
| Experimental | linuxPackages_latest | Newest mainline branch in this pin |

The version labels come from the running release. A newer publisher may have moved the pin. Performance is a candidate to benchmark, with no guaranteed FPS advantage. Zen and Experimental can share an upstream version while using different builds.

Selecting a kernel stages a complete signed system generation with matching modules, firmware references, initrd, filesystem and software profile. It may also include newer apps. Updates follow the selected generation's channel. **Roll back system** reverts the whole generation. At boot, choose a retained generation in systemd-boot for one session. Generation retention and Nix garbage collection control disk usage. Never remove kernel files by hand.

## QEMU graphics

Use only trusted guest images and programs with acceleration. These modes expose additional host graphics interfaces. They share a render device and leave the workstation GPU attached to the host.

```sh
PT_GPU=venus tools/vm live
PT_GPU=venus tools/vm install
PT_GPU=venus tools/vm boot .work/guest.XXXXXXXX
```

Use the same mode on each launch. Boot only a powered-off guest. The default `basic` uses virtio-vga. `virgl` enables OpenGL, while `venus` additionally enables Vulkan via shared resources and a 4 GiB host memory window. The Venus launcher currently targets AMD RADV on an accessible renderD128. The Mesa paths and SDL settings are scoped to the launcher. Reset to basic if the display fails. No PCI passthrough or firmware changes are required.

These checks exercise graphics APIs, launcher settings and signed transitions in disposable guests. They do not certify hardware performance, anti-cheat, VRR, HDR, power management or commercial games. See the [QEMU virtio-gpu documentation](https://www.qemu.org/docs/master/system/devices/virtio/virtio-gpu.html) and [Mesa Venus documentation](https://docs.mesa3d.org/drivers/venus.html).

```sh
python3 -B -m unittest discover -s tests
node tests/worker.mjs
python3 tools/test-graphics.py
PT_GPU=virgl python3 tools/test-graphics.py
PT_GPU=venus PT_TEST_GAMESCOPE=1 python3 tools/test-graphics.py
# Requires a current local development publication and tools/serve-updates.
PT_DISK_SIZE=20G python3 tools/test-kernel.py
```
