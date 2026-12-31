# Runs the desktop app's own node, npx, uvx and jbang launchers as on Sona
# Linux: no /bin/bash and no libraries in the usual places, and nix-ld, which
# Sona turns on, for the programs the launchers download. Needs the internet.
{
  lib,
  buildEnv,
  bubblewrap,
  cacert,
  runCommand,
  writeShellApplication,
  # What every NixOS computer has on its PATH, as far as launchers use it
  bash,
  coreutils,
  curl,
  findutils,
  gawk,
  gnugrep,
  gnused,
  gnutar,
  gzip,
  which,
  xz,
  # nix-ld and its default libraries (nixos/modules/programs/nix-ld.nix)
  nix-ld,
  stdenv,
  acl,
  attr,
  bzip2,
  libsodium,
  libssh,
  libxml2,
  openssl,
  systemd,
  util-linux,
  zlib,
  zstd,
  goose,
}:

let
  system = buildEnv {
    name = "launcher-check-system";
    pathsToLink = [ "/bin" ];
    paths = [
      bash
      coreutils
      curl
      findutils
      gawk
      gnugrep
      gnused
      gnutar
      gzip
      which
      xz
    ];
    ignoreCollisions = true;
  };
  libraries = buildEnv {
    name = "launcher-check-libraries";
    pathsToLink = [ "/lib" ];
    paths = map lib.getLib [
      acl
      attr
      bzip2
      curl
      libsodium
      libssh
      libxml2
      openssl
      stdenv.cc.cc
      systemd
      util-linux
      xz
      zlib
      zstd
    ];
    ignoreCollisions = true;
  };
  etc = runCommand "launcher-check-etc" { } ''
    mkdir -p "$out/ssl/certs"
    ln -s ${cacert}/etc/ssl/certs/ca-bundle.crt "$out/ssl/certs/ca-certificates.crt"
    printf 'ID=nixos\nNAME=NixOS\n' > "$out/os-release"
    printf 'hosts: files dns\n' > "$out/nsswitch.conf"
    printf '127.0.0.1 localhost\n' > "$out/hosts"
    printf 'tester:x:%s:100::/home/tester:/bin/sh\n' 1000 > "$out/passwd"
    touch "$out/resolv.conf"
  '';
  launchers = "${goose}/share/goose-desktop/resources/bin";
in
writeShellApplication {
  name = "goose-launcher-check";
  runtimeInputs = [
    bubblewrap
    coreutils
    gnugrep
  ];
  text = ''
    report="$(realpath -m "$1")"
    mkdir -p "$report"
    home="$(mktemp -d)"
    failed=0

    try() {
      local name="$1" wanted="$2"
      shift 2
      echo "== $*"
      if timeout 600 bwrap --unshare-user --uid 1000 --gid 100 --die-with-parent \
        --ro-bind /nix /nix --proc /proc --dev /dev --tmpfs /tmp \
        --bind "$home" /home/tester --chdir /home/tester \
        --ro-bind ${etc} /etc --ro-bind "$(readlink -f /etc/resolv.conf)" /etc/resolv.conf \
        --symlink ${bash}/bin/sh /bin/sh \
        --symlink ${coreutils}/bin/env /usr/bin/env \
        --symlink ${nix-ld}/libexec/nix-ld /lib64/ld-linux-x86-64.so.2 \
        --clearenv --setenv HOME /home/tester --setenv USER tester \
        --setenv LANG C.UTF-8 \
        --setenv PATH ${system}/bin:${launchers} \
        --setenv NIX_LD ${stdenv.cc.bintools.dynamicLinker} \
        --setenv NIX_LD_LIBRARY_PATH ${libraries}/lib \
        "$@" > "$report/$name.out" 2> "$report/$name.err" < /dev/null &&
        grep -E "$wanted" "$report/$name.out"
      then
        echo "PASS: $name"
      else
        echo "FAIL: $name"
        tail -n 25 "$report/$name.out" "$report/$name.err"
        failed=1
      fi
    }

    # Not in the sandbox by accident: this must fail.
    if bwrap --ro-bind /nix /nix --symlink ${bash}/bin/sh /bin/sh ${bash}/bin/sh -c '[ -e /bin/bash ]'; then
      echo "::error::the sandbox has /bin/bash, which NixOS has not"
      exit 1
    fi

    # Each runs a small program, as goose does with an extension.
    printf 'class hello { public static void main(String[] a) { System.out.println("java " + 6 * 7); } }\n' > "$home/hello.java"
    try node '^node 42$' node -e 'console.log("node", 6 * 7)'
    try npx '< moo >' npx --yes cowsay moo
    try uvx '< moo >' uvx pycowsay moo
    try jbang '^java 42$' jbang /home/tester/hello.java
    exit "$failed"
  '';
}
