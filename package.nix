# goose for NixOS and Sona Linux: the `goose` command and the Goose desktop app.
#
#   pkgs.callPackage ./package.nix { }
#
# Adapted from goose-cli and goose-desktop in nixpkgs. The Rust program and the
# web part of the app are separate derivations, so changing one does not
# rebuild the other.
{
  lib,
  stdenv,
  rustPlatform,
  fetchPnpmDeps,
  pnpmConfigHook,
  copyDesktopItems,
  makeDesktopItem,
  makeWrapper,
  # Rust program
  aws-lc,
  cmake,
  dbus,
  libxcb,
  llvmPackages,
  oniguruma,
  openssl,
  pkg-config,
  protobuf,
  sqlite,
  zstd,
  # Desktop app
  electron_45,
  gitMinimal,
  jbang,
  jdk17,
  nodejs_24,
  pnpm_10,
  python3,
  zip,
  # Programs goose calls while it runs
  bash,
  curl,
  gzip,
  procps,
  ripgrep,
  uv,
  which,
  wl-clipboard,
  wmctrl,
  wtype,
  xclip,
  xdg-utils,
  xdotool,
  xwininfo,

  # Not called `src`: nixpkgs has a package of that name, which callPackage
  # would pass here.
  gooseSource ? ./.,
}:

let
  inherit ((lib.importTOML (gooseSource + "/Cargo.toml")).workspace.package) version;

  nodejs = nodejs_24;
  pnpm = pnpm_10.override { nodejs-slim = nodejs; };
  electron = electron_45;

  # The part of the repository under the given paths, so that a change
  # elsewhere does not cause a rebuild.
  sourceOf =
    name: paths:
    lib.cleanSourceWith {
      inherit name;
      src = gooseSource;
      filter =
        path: _type:
        let
          relative = lib.removePrefix "${toString gooseSource}/" (toString path);
        in
        baseNameOf path != "node_modules"
        && lib.any (
          wanted:
          relative == wanted
          || lib.hasPrefix "${wanted}/" relative
          || lib.hasPrefix "${relative}/" wanted
        ) paths;
    };

  meta = {
    homepage = "https://github.com/joshknnd1982/goose";
    license = lib.licenses.asl20;
    platforms = [ "x86_64-linux" ];
  };

  cli = rustPlatform.buildRustPackage {
    pname = "goose-cli";
    inherit version;

    src = sourceOf "goose-cli-source" [
      ".cargo"
      "Cargo.lock"
      "Cargo.toml"
      "crates"
    ];

    cargoLock = {
      lockFile = gooseSource + "/Cargo.lock";
      outputHashes."cudaforge-0.1.6" = "sha256-w0e/mfx08BkphDEFEWxuyxyZu/gHiG0m6RHx+3BLzDY=";
    };

    cargoBuildFlags = [
      "--package"
      "goose-cli"
      "--bin"
      "goose"
    ];
    # `goose update` would try to replace its own file in the Nix store.
    buildFeatures = [ "disable-update" ];

    nativeBuildInputs = [
      cmake
      pkg-config
      protobuf
      rustPlatform.bindgenHook
    ];

    buildInputs = [
      aws-lc
      dbus
      libxcb
      oniguruma
      openssl
      sqlite
      zstd
    ];

    env.LIBCLANG_PATH = "${lib.getLib llvmPackages.libclang}/lib";

    # The tests need the network, a keyring and a session bus.
    doCheck = false;

    meta = meta // {
      description = "Open source AI agent for the terminal";
      mainProgram = "goose";
    };
  };

  ui = stdenv.mkDerivation (finalAttrs: {
    pname = "goose-desktop-ui";
    inherit version;
    __structuredAttrs = true;
    strictDeps = true;

    src = sourceOf "goose-desktop-source" [
      "crates/goose/acp-meta.json"
      "crates/goose/acp-schema.json"
      "ui"
    ];
    sourceRoot = "goose-desktop-source/ui";

    pnpmWorkspaces = [
      "@aaif/goose-binary-linux-x64"
      "@aaif/goose-acp-client"
      "goose-app"
    ];
    pnpmInstallFlags = [
      "--cpu=x64"
      "--libc=glibc"
      "--os=linux"
    ];
    prePnpmInstall = ''
      pnpm config set --json supportedArchitectures '{"os":["linux"],"cpu":["x64"],"libc":["glibc"]}'
    '';
    pnpmDeps = fetchPnpmDeps {
      inherit (finalAttrs)
        pname
        version
        src
        sourceRoot
        pnpmWorkspaces
        pnpmInstallFlags
        prePnpmInstall
        ;
      inherit pnpm;
      fetcherVersion = 3;
      hash = "sha256-2uXQa1TOiqcsfw49xXi2xo6PSIlxmQe41V42+62YRkw=";
    };

    env = {
      ELECTRON_SKIP_BINARY_DOWNLOAD = "1";
      # Updates come from Nix; the app must not download and install its own.
      GOOSE_DISABLE_UPDATES = "1";
    };

    nativeBuildInputs = [
      gitMinimal
      nodejs
      pnpm
      pnpmConfigHook
      python3
      zip
    ];
    # For the first line of the launchers in desktop/src/bin: NixOS has no
    # /bin/bash.
    buildInputs = [ bash ];

    # The app runs on nixpkgs' electron, whose resources directory is not ours.
    # The launcher below says where ours is.
    postPatch = ''
      substituteInPlace desktop/src/main.ts desktop/src/utils/autoUpdater.ts \
        --replace-fail "process.resourcesPath" \
          "(process.env.GOOSE_RESOURCES_PATH || process.resourcesPath)"

      # The app's launchers for extensions download node, uv and java with
      # hermit. That cannot work on NixOS: the script hermit writes needs
      # /bin/bash and /usr/bin/basename, and hermit refuses a changed one. So
      # only that step is replaced, by the same programs from nixpkgs.
      useNixPrograms() {
        sed -i '/^HERMIT_SETUP_LOCK_DIR=/,/^trap - EXIT$/c\mkdir -p "''${MCP_HERMIT_DIR}"; cd "''${MCP_HERMIT_DIR}"; export PATH="'"$2"':''${PATH}"' "$1"
        grep -qF "$2" "$1"
        ! grep -q "hermit install" "$1"
      }
      useNixPrograms desktop/src/bin/node-setup-common.sh ${lib.makeBinPath [ nodejs ]}
      useNixPrograms desktop/src/bin/uvx ${
        lib.makeBinPath [
          uv
          python3
        ]
      }
      useNixPrograms desktop/src/bin/jbang ${
        lib.makeBinPath [
          (jbang.override { jdk = jdk17; })
          jdk17
        ]
      }
    '';

    buildPhase = ''
      runHook preBuild

      export HOME="$(mktemp -d)"
      export npm_config_nodedir=${electron.headers}
      export ELECTRON_PLATFORM=linux
      export ELECTRON_ARCH=x64

      # Electron Forge wants to download Electron; give it nixpkgs' copy.
      substituteInPlace node_modules/@electron-forge/core-utils/dist/electron-version.js \
        --replace-fail "return version" "return '${electron.version}'"
      cp -r ${electron.dist} electron-dist
      chmod -R u+w electron-dist
      (cd electron-dist && zip -0Xqr ../electron.zip .)
      rm -r electron-dist
      substituteInPlace node_modules/@electron/packager/dist/packager.js \
        --replace-fail "await this.getElectronZipPath(downloadOpts)" "'$(pwd)/electron.zip'"

      pnpm --dir goose-acp-client run build
      pnpm --dir desktop run i18n:compile
      pnpm --dir desktop exec electron-forge package --platform=linux --arch=x64

      runHook postBuild
    '';

    installPhase = ''
      runHook preInstall

      packaged="$(echo desktop/out/*-linux-x64/resources)"
      resources="$out/share/goose-desktop/resources"
      mkdir -p "$resources"
      cp -r "$packaged"/app.asar* "$packaged/bin" "$packaged/images" "$resources/"
      install -Dm644 desktop/src/images/icon-512.png \
        "$out/share/icons/hicolor/512x512/apps/goose-desktop.png"
      install -Dm644 desktop/src/images/icon.svg \
        "$out/share/icons/hicolor/scalable/apps/goose-desktop.svg"

      runHook postInstall
    '';

    meta = meta // {
      description = "Web part of the Goose desktop app";
    };
  });

  # Added after the user's own PATH.
  runtimePrograms = [
    bash
    curl
    gitMinimal
    gzip
    procps
    python3
    ripgrep
    which
    wl-clipboard
    wmctrl
    wtype
    xclip
    xdg-utils
    xdotool
    xwininfo
  ];
  # The desktop app brings its own node, npx, uvx and jbang launchers, which also
  # set up other registries, and looks for them after everything on its PATH. So
  # node and uv are only given to the goose command, which has no launchers.
  desktopPath = lib.makeBinPath runtimePrograms;
  cliPath = lib.makeBinPath (
    runtimePrograms
    ++ [
      nodejs
      uv
    ]
  );
in
stdenv.mkDerivation {
  pname = "goose-desktop";
  inherit version;

  dontUnpack = true;
  strictDeps = true;

  nativeBuildInputs = [
    copyDesktopItems
    makeWrapper
  ];

  # Chromium turns its accessibility tree on by itself only when it finds a
  # process called "orca". Linda and other screen readers need it too, so it is
  # always on: the switch builds the tree and ACCESSIBILITY_ENABLED connects it
  # to AT-SPI even when the app starts before the screen reader.
  #
  # app.asar is given by its real path: Electron cannot open one through a
  # symbolic link.
  installPhase = ''
    runHook preInstall

    resources="$out/share/goose-desktop/resources"
    mkdir -p "$resources/bin"
    ln -s ${ui}/share/goose-desktop/resources/images "$resources/images"
    ln -s ${ui}/share/icons "$out/share/icons"

    makeWrapper ${lib.getExe cli} "$out/bin/goose" \
      --suffix PATH : ${cliPath}
    ln -s ${ui}/share/goose-desktop/resources/bin/* "$out/bin/goose" "$resources/bin/"

    makeWrapper ${lib.getExe electron} "$out/bin/goose-desktop" \
      --inherit-argv0 \
      --add-flags ${ui}/share/goose-desktop/resources/app.asar \
      --add-flags --force-renderer-accessibility \
      --add-flags "\''${NIXOS_OZONE_WL:+\''${WAYLAND_DISPLAY:+--ozone-platform-hint=auto --enable-features=WaylandWindowDecorations --enable-wayland-ime=true}}" \
      --set-default ACCESSIBILITY_ENABLED 1 \
      --set ELECTRON_FORCE_IS_PACKAGED 1 \
      --set GOOSE_RESOURCES_PATH "$resources" \
      --suffix PATH : ${desktopPath}

    runHook postInstall
  '';

  # The file is called Goose.desktop because the app gives that name to the
  # desktop (desktopName in ui/desktop/package.json) for its window and for
  # goose:// links.
  desktopItems = [
    (makeDesktopItem {
      name = "Goose";
      desktopName = "Goose";
      genericName = "AI agent";
      comment = "AI agent that works on your computer";
      exec = "goose-desktop %U";
      icon = "goose-desktop";
      categories = [
        "Development"
        "Utility"
      ];
      keywords = [
        "AI"
        "agent"
        "assistant"
        "chat"
      ];
      startupWMClass = "Goose";
      mimeTypes = [ "x-scheme-handler/goose" ];
    })
  ];

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    HOME="$(mktemp -d)" "$out/bin/goose" --version | grep -F "${version}"
    runHook postInstallCheck
  '';

  passthru = {
    inherit cli electron ui;
    inherit (ui) pnpmDeps;
  };

  meta = meta // {
    description = "Accessible AI agent: the Goose desktop app and the goose command";
    mainProgram = "goose-desktop";
  };
}
