# Runs desktop_check.py on a virtual screen with a session bus and the AT-SPI
# accessibility service, and with nothing from the machine around it: no
# variables, and only programs from Nix.
{
  lib,
  at-spi2-core,
  coreutils,
  dbus,
  dejavu_fonts,
  glib,
  gobject-introspection,
  makeFontsConf,
  openbox,
  procps,
  python3,
  runtimeShell,
  scrot,
  writeShellApplication,
  xdotool,
  xprop,
  xvfb-run,
  goose,
}:

let
  python = python3.withPackages (packages: [ packages.pygobject3 ]);
  typelibs = lib.makeSearchPath "lib/girepository-1.0" (
    map lib.getLib [
      at-spi2-core
      glib
      gobject-introspection
    ]
  );
in
writeShellApplication {
  name = "goose-desktop-check";
  inheritPath = false;
  runtimeInputs = [
    coreutils
    dbus
    openbox
    procps
    python
    scrot
    xdotool
    xprop
    xvfb-run
  ];
  text = ''
    report="$(realpath -m "$1")"
    mkdir -p "$report"
    work="$(mktemp -d)"
    mkdir -m 700 "$work/home" "$work/run"

    env -i \
      PATH="$PATH" \
      HOME="$work/home" \
      USER=tester \
      LANG=C.UTF-8 \
      SHELL=${runtimeShell} \
      TMPDIR="$work" \
      XDG_RUNTIME_DIR="$work/run" \
      XDG_DATA_DIRS="${at-spi2-core}/share:${goose}/share" \
      FONTCONFIG_FILE=${makeFontsConf { fontDirectories = [ dejavu_fonts ]; }} \
      GI_TYPELIB_PATH="${typelibs}" \
      xvfb-run --auto-servernum --server-args="-screen 0 1280x1024x24" \
      dbus-run-session --config-file=${dbus}/share/dbus-1/session.conf -- \
      python ${./desktop_check.py} ${goose} "$report"
  '';
}
