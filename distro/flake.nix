{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/1fbe61b5b2777efca71359c92e61e1a638760997";
  inputs.amp.url = "path:./sources/staramp";
  inputs.amp.inputs.nixpkgs.follows = "nixpkgs";
  inputs.fold.url = "path:./sources/starfold";
  inputs.fold.inputs.nixpkgs.follows = "nixpkgs";
  inputs.fold.inputs.staramp-native.follows = "amp";
  inputs.vtPkgs.url = "github:NixOS/nixpkgs/1e69be93f90631933f1b6cb823bc985c152d2575";
  outputs = { self, nixpkgs, amp, fold, vtPkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      fleet = (import ./fleet.nix { inherit pkgs; vt = vtPkgs.legacyPackages.${system}.libghostty-vt; }) // { starfold = fold.packages.${system}.default; staramp = amp.packages.${system}.default; };
      machine = live: module: nixpkgs.lib.nixosSystem {
        inherit system;
        specialArgs = { inherit fleet live; } // nixpkgs.lib.optionalAttrs live {
          inherit targets;
          source = self.outPath;
        };
        modules = [ ./desktop.nix module ];
      };
      variants = [ "ext4-desktop" "ext4-developer" "btrfs-desktop" "btrfs-developer" ];
      targets = nixpkgs.lib.genAttrs variants (name:
        (machine false (./profiles + "/${name}.nix")).config.system.build.toplevel);
      installed = machine false ./configuration.nix;
      image = machine true ./live.nix;
    in {
      nixosConfigurations = { inherit installed image; playtronics = installed; };
      packages.${system} = fleet // targets // { iso = image.config.system.build.isoImage; vmTools = pkgs.qemu; };
    };
}
