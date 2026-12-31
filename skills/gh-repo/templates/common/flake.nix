{
  description = "@description@";

  inputs.nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      inherit (nixpkgs) lib;
      eachSystem =
        make:
        lib.genAttrs [
@nix_systems@
        ] (system: make nixpkgs.legacyPackages.${system});
    in
    {
@service_module@
      packages = eachSystem (pkgs: {
        default = pkgs.callPackage ./nix/package.nix { };
      });

      devShells = eachSystem (pkgs: {
        default = pkgs.mkShell {
          inputsFrom = [ self.packages.${pkgs.stdenv.hostPlatform.system}.default ];
          packages = with pkgs; [
@nix_tools@
          ];
        };
      });

      formatter = eachSystem (pkgs: pkgs.nixfmt-tree);

@checks@
    };
}
