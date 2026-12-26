{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/1fbe61b5b2777efca71359c92e61e1a638760997";
  inputs.cord.url = "path:./sources/starcord";
  inputs.cord.inputs.nixpkgs.follows = "nixpkgs";
  inputs.cord.inputs.flake-utils.follows = "amp/flake-utils";
  inputs.messages.url = "path:./sources/starmessages";
  inputs.messages.inputs.nixpkgs.follows = "nixpkgs";
  inputs.messages.inputs.flake-utils.follows = "amp/flake-utils";
  inputs.flux.url = "path:./sources/starflux";
  inputs.flux.inputs.nixpkgs.follows = "nixpkgs";
  inputs.flux.inputs.flake-utils.follows = "amp/flake-utils";
  inputs.screen.url = "path:./sources/starscreen";
  inputs.screen.inputs.nixpkgs.follows = "nixpkgs";
  inputs.screen.inputs.flake-utils.follows = "amp/flake-utils";
  inputs.amp.url = "path:./sources/staramp";
  inputs.amp.inputs.nixpkgs.follows = "nixpkgs";
  inputs.fold.url = "path:./sources/starfold";
  inputs.fold.inputs.nixpkgs.follows = "nixpkgs";
  inputs.fold.inputs.staramp-native.follows = "amp";
  inputs.vtPkgs.url = "github:NixOS/nixpkgs/1e69be93f90631933f1b6cb823bc985c152d2575";
  outputs = { self, nixpkgs, amp, fold, cord, messages, flux, screen, vtPkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      fleet = (import ./fleet.nix { inherit pkgs; vt = vtPkgs.legacyPackages.${system}.libghostty-vt; }) // {
        starcord = cord.packages.${system}.default;
        starmessages = messages.packages.${system}.default.overrideAttrs (_: {
          src = ./sources/starmessages;
        });
        starfold = fold.packages.${system}.default;
        staramp = amp.packages.${system}.default;
      };
      devFleet = {
        # Keep preview sources paired with the manifest trusted by this FLUX binary.
        starflux = flux.packages.${system}.default.overrideAttrs (_: {
          patches = [ ./starflux-preview.patch ];
        });
        starscreen = screen.packages.${system}.default;
      };
      machine = live: module: nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = { inherit fleet live devFleet; } // nixpkgs.lib.optionalAttrs live {
          inherit targets;
          source = self.outPath;
        };
        modules = [ ./desktop.nix module ];
      };
      variants = [ "ext4-desktop" "ext4-developer" "btrfs-desktop" "btrfs-developer" ];
      targets = nixpkgs.lib.genAttrs variants (name:
        (machine false (./profiles + "/${name}.nix")).config.system.build.toplevel);
      # Alternative kernels are signed independently and never pulled into the ISO.
      alternatives = builtins.listToAttrs (nixpkgs.lib.concatMap (name:
        map (kernel: {
          name = name + "-" + kernel;
          value = (machine false {
            imports = [ (./profiles + "/${name}.nix") ];
            playtronics.kernel = kernel;
          }).config.system.build.toplevel;
        }) [ "zen" "lts" "latest" ]) variants);
      installed = machine false ./configuration.nix;
      image = machine true ./live.nix;
    in {
      nixosConfigurations = { inherit installed image; playtronics = installed; };
      packages.${system} = fleet // devFleet // targets // alternatives // { vmMesa = pkgs.mesa; iso = image.config.system.build.isoImage; vmTools = pkgs.qemu; };
    };
}
