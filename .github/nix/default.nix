# The Nix package and its check, built with the nixpkgs commit Sona Linux uses
# (NIXPKGS_REV in .github/workflows/nix.yml).
let
  rev = builtins.getEnv "NIXPKGS_REV";
  pkgs = import (fetchTarball "https://github.com/NixOS/nixpkgs/archive/${rev}.tar.gz") { };
in
rec {
  package = pkgs.callPackage ../../package.nix { };
  check = pkgs.callPackage ./desktop-check.nix { goose = package; };
  launcher-check = pkgs.callPackage ./launcher-check.nix { goose = package; };
}
