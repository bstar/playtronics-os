{ pkgs, vt }:
let
  inherit (pkgs) lib;
  libs = with pkgs; [
    wayland libxkbcommon libinput libdrm libgbm seatd systemdLibs libglvnd
  ];
  starwm = pkgs.rustPlatform.buildRustPackage {
  pname = "starwm";
  version = "0.1.0";
  src = lib.fileset.toSource {
    root = ./sources/starwm;
    fileset = lib.fileset.unions [
      ./sources/starwm/Cargo.toml ./sources/starwm/Cargo.lock ./sources/starwm/.cargo/config.toml ./sources/starwm/build.rs
      ./sources/starwm/src ./sources/starwm/desk/Cargo.toml ./sources/starwm/desk/src ./sources/starwm/fonts
    ];
  };
  patches = [ ./starwm-accents.patch ./starwm-arcade-first.patch ./starwm-campfire.patch ]
    ++ lib.optional (!(builtins.pathExists ./sources/starwm/src/wl/satellite.rs)) ./starwm-xwayland.patch;
  postPatch = ''
    # GTK 3 on Wayland does not negotiate xdg-decoration. Use the same
    # STAR/WM frame as Connections, scoped to our two GTK tools.
    substituteInPlace desk/src/lib.rs \
      --replace-fail 'if app == "org.starwm.Connections" {' \
        'if app == "org.starwm.Connections" || app == "org.playtronics.Setup" || app == "playtronics-optimization" {'
    substituteInPlace src/session/input.rs --replace-fail "kitty || foot || alacritty" "starport"
    sed -i "s/let now = std::time::SystemTime.*/let now = 0x$(printf %s \"$out\" | sha256sum | cut -c1-16)u64;/" build.rs
    grep -q 'let now = 0x' build.rs
  '';
  cargoLock.lockFile = ./sources/starwm/Cargo.lock;
  cargoBuildFlags = [ "--workspace" "--locked" ];
  # The Nix Cargo hook sets target rustflags, shadowing [build].rustflags.
  # Extend that target's flags so both dylibs and the binary share libstd.
  env.CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_RUSTFLAGS = "-Cprefer-dynamic";
  nativeBuildInputs = [ pkgs.pkg-config pkgs.patchelf ];
  buildInputs = libs;
  doCheck = false;
  installPhase = ''
    runHook preInstall
    cd target/${pkgs.stdenv.hostPlatform.rust.rustcTarget}/release
    mkdir -p "$out/bin"
    cp starwm libstarwm.so libstarwm_desk.so libstd-*.so "$out/bin/"
    for file in "$out/bin"/{starwm,libstarwm*.so}; do
      # Resolve the bundled libstd before rustc's own runtime directory.
      patchelf --set-rpath "$out/bin:$(patchelf --print-rpath "$file"):${lib.makeLibraryPath libs}" "$file"
    done
    runHook postInstall
  '';
  doInstallCheck = true;
  installCheckPhase = ''
    "$out/bin/starwm" --help >/dev/null
    loader=$(patchelf --print-interpreter "$out/bin/starwm")
    for file in "$out/bin"/{starwm,libstarwm*.so}; do
      deps=$(env -i "$loader" --list "$file")
      grep -F "=> $out/bin/libstd-" <<< "$deps"
      if [[ $file != "$out/bin/libstarwm.so" ]]; then
        grep -F "=> $out/bin/libstarwm.so " <<< "$deps"
      fi
    done
  '';
};
  starport = pkgs.rustPlatform.buildRustPackage {
    pname = "starport";
    version = "0.1.0";
    src = ./sources/starport;
    nativeCheckInputs = [ pkgs.bash ];
    preCheck = ''
      export HOME="$TMPDIR" SHELL="${pkgs.runtimeShell}"
      export RUST_TEST_THREADS=1
    '';
    cargoLock = {
      lockFile = ./sources/starport/Cargo.lock;
      outputHashes."starcore-0.28.0" = "sha256-4m9WJO0J181Qy4TrQoeGPpxTlrmG20umr71QGaDGVE8=";
    };
    nativeBuildInputs = with pkgs; [ pkg-config rustPlatform.bindgenHook makeWrapper ];
    buildInputs = with pkgs; [ ffmpeg alsa-lib wayland libxkbcommon aws-lc ];
    GHOSTTY_VT_LIB_DIR = "${vt.dev}/lib";
    postFixup = ''
      wrapProgram "$out/bin/starport" --prefix LD_LIBRARY_PATH : ${lib.makeLibraryPath (with pkgs; [ wayland libxkbcommon vulkan-loader libglvnd alsa-lib ])}
    '';
  };
in { inherit starwm starport; }
