# Runs reader_check.py on a virtual screen, with Marco, the window manager of
# Sona's desktop, and nothing from the machine around it but the network.
#
#   goose-reader-check orca|linda GOOSE_PACKAGE REPORT_DIRECTORY [LINDA_PROGRAM]
{
  pkgs ? import (fetchTarball "https://github.com/NixOS/nixpkgs/archive/${builtins.getEnv "NIXPKGS_REV"}.tar.gz") { },
}:

let
  inherit (pkgs) lib;
  python = pkgs.python3.withPackages (packages: [ packages.pygobject3 ]);
  typelibs = lib.makeSearchPath "lib/girepository-1.0" (
    map lib.getLib [
      pkgs.at-spi2-core
      pkgs.glib
      pkgs.gobject-introspection
    ]
  );
  schemas = lib.concatMapStringsSep ":" (package: "${package}/share/gsettings-schemas/${package.name}") [
    pkgs.gsettings-desktop-schemas
    pkgs.marco
  ];
in
pkgs.writeShellApplication {
  name = "goose-reader-check";
  inheritPath = false;
  runtimeInputs = [
    pkgs.bash
    pkgs.coreutils
    pkgs.dbus
    pkgs.gnugrep
    pkgs.marco
    pkgs.procps
    pkgs.scrot
    pkgs.speechd
    pkgs.which
    pkgs.xdotool
    pkgs.xprop
    pkgs.xvfb-run
    python
  ];
  text = ''
    reader="$1"
    report="$(realpath -m "$3")"
    program="''${4:-${pkgs.orca}/bin/orca}"
    mkdir -p "$report"
    work="$(mktemp -d)"
    mkdir -m 700 "$work/home" "$work/run"

    env -i \
      PATH="$PATH" \
      HOME="$work/home" \
      USER=tester \
      LANG=C.UTF-8 \
      SHELL=${pkgs.runtimeShell} \
      TMPDIR="$work" \
      XDG_RUNTIME_DIR="$work/run" \
      XDG_SESSION_TYPE=x11 \
      XDG_DATA_DIRS="${pkgs.at-spi2-core}/share:${schemas}:$2/share" \
      FONTCONFIG_FILE=${pkgs.makeFontsConf { fontDirectories = [ pkgs.dejavu_fonts ]; }} \
      PAGE_TYPELIBS="${typelibs}" \
      xvfb-run --auto-servernum --server-args="-screen 0 1280x1024x24" \
      dbus-run-session --config-file=${pkgs.dbus}/share/dbus-1/session.conf -- \
      python ${./reader_check.py} "$reader" "$2" "$report" "$program"
  '';
}
