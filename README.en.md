# Réseau maison Local

[Français](README.md) · **English**

[![Tests and downloads](https://github.com/wirdman03/reseau-maison/actions/workflows/desktop.yml/badge.svg)](https://github.com/wirdman03/reseau-maison/actions/workflows/desktop.yml)

[Download the latest beta](https://github.com/wirdman03/reseau-maison/releases) · [All releases](https://github.com/wirdman03/reseau-maison/releases) · [Validation report (French)](verification/UNIVERSAL-1.1.md)

A free, open-source desktop application for understanding your network: devices, services, connections and home automation, with personal layouts and an automatic layout based on known relationships.

**Beta 1.1.0-beta.1 · macOS 13 or later, Intel and Apple Silicon · Windows 10/11 x64.** GitHub Actions runs native Windows and macOS checks before publishing downloads. Test evidence and limitations are kept in `verification/`. Actual devices and firmware versions still need to be checked for each connector.

Currently validated on macOS 15 Intel and Apple Silicon, and a GitHub Windows test machine. **macOS 26 is not yet qualified**: the bundled engine failed to start within the time limit on the GitHub macOS 26.7.2 runner. See the [detailed report (French)](verification/UNIVERSAL-1.1.md). The engine's declared macOS 13 minimum does not mean every macOS version has been tested.

This page and the AI adaptation guide are available in English. **The application's interface is currently in French.** French labels below help you find the relevant controls.

## Install and get started

- **Mac:** open the DMG, drag **Reseau maison Local** to Applications, then open it normally.
- **Windows:** use the published `.exe` installer, or extract the entire ZIP and open `Reseau maison Local.exe`. Keep all the adjacent folders with the portable executable.
- The packages include the required runtime. Python and Node are only needed separately for development; no Terminal commands are needed to use the packaged application.

These beta packages do not have Apple/Microsoft publisher certificates. The Mac bundle is signed locally and is not notarized. The operating system may request confirmation or block an Internet download. Distribution without this friction requires publisher signing certificates. The application does not disable system protections.

Onboarding lets you choose views, optionally identify the local computer, then connect your router and services. Each connection explains what it reads, asks for consent, performs a test and offers a separate activation step. You can skip everything and start with an empty dashboard.

![Onboarding with synthetic data; interface in French](docs/accueil.png)

## Screenshots

Beta 1.1 screenshots using entirely synthetic data: no devices, accounts or observations from the reference personal network. Names and measurements only illustrate the views. Click an image to view it at full size. The application interface is currently in French.

**Overview** — present devices, services and available measurements.

![Overview with synthetic data](docs/screenshots/vue-ensemble-1.1.png)

**Automatic topology, gray dark theme** — local network, external hosting, access paths and services under their hosts. Personal layout remains separate.

![Automatic topology in the gray theme, with synthetic data](docs/screenshots/carte-automatique-1.1.png)

**Home automation map** — rooms, expandable groups, states and power readings when provided by a source.

![Expanded home automation map with synthetic data](docs/screenshots/domotique-1.1.png)

**Service status** — host, health check result and observed activity, distinguishing a TCP response from an application response.

![Service status with synthetic data](docs/screenshots/services-1.1.png)

## Use it with any provider

The map supports any router brand, hosting provider, VPN, tunnel or relay. **Ajouter un élément** (Add an item) lets you declare and edit sites, routers, networks, servers, applications and devices. Declared lights, outlets and sensors also appear on the home automation map, with your own system names. No particular connector is required to use the map.

Generic readers complement the specialized connectors: HTTP(S), TCP, DNS, the Mac/Windows neighbor cache without scanning, CSV/JSON imports with field mapping, and a continuously refreshed JSON API with Bearer, HTTP Basic or a custom authentication header. IDs are stable, relationships remain explicit and unmapped fields are not retained.

**Provider-neutral organization and adaptation do not mean automatic access to every proprietary API.** Data a device does not expose stays unknown. The local cache is partial; an imported export is not a live measurement. A JSON API can be configured through the interface; another protocol can be added to the open-source code.

[Adapt the application with your AI: guide and ready-to-use prompt](docs/ADAPT-WITH-AI.en.md) · [Adaptation skill (French)](skills/adapter-reseau/SKILL.md). The interface offers an optional export of declared context, without vault keys and without sending anything to an AI model.

## Available connections

| Source | What it reads | Limitation |
| --- | --- | --- |
| Zyxel NR | Your session, 2.4/5 GHz Wi-Fi associations and modem clients | Protocol tested against synthetic equipment. Other models/firmware need verification. No settings are written. |
| Other router | Checks the address you provide | Does not discover clients without a suitable reader. |
| HTTP / HTTPS | Availability, latency and protected access at a chosen path | Does not provide traffic or users. |
| TCP / DNS | Checks a specific IP and port | No scanning or measurement of your entire Internet connection. |
| Local neighbors | macOS ARP cache / Windows Get-NetNeighbor, with an interface filter | Partial; does not prove current presence or provide the router's complete client list. |
| CSV / JSON export | Selected fields and relationships, from any provider | One-time import; does not establish current presence. |
| JSON API | Refreshed GET requests, selected fields or the v2 contract | Only data actually exposed and authorized. |
| Manual declaration | All map roles and home automation objects | Declared configuration, not telemetry. |
| Home Assistant | Selected entities and their states | Requires your token; does not control devices. |
| Plex | Sessions, players and bitrate reported by Plex | Requires your key; media titles are not collected by default. |
| Local Tailscale | Peers and paths reported by the CLI | Tailscale must already be installed and connected. No routes or ACLs are changed. |
| Local Docker | Container names, ports and status | Docker must already be running; no containers are created or restarted. |
| macOS services | launchd inventory | Optional and Mac-only. |
| Network v2 file | Validated metadata from another tool | One-time import, not continuous discovery. |

You choose the **actual host server** and its location. A remote service stays outside the home. Missing links, traffic measurements and unidentified owners stay explicitly unknown. Consent alone cannot create a reader for an undocumented router protocol.

The three maps, device/service views, light/dark/gray themes, full-screen display and personal/automatic layouts are retained from the original kit. New services from an authorized inventory are placed under their known host. Automatic layout does not overwrite personal positions.

## Data and credentials

Data stays in the current user's application folder:

- macOS: `~/Library/Application Support/ReseauMaisonLocal/`
- Windows: `%APPDATA%\ReseauMaisonLocal\`

Configuration and layouts are saved automatically. Files contain the names, addresses and observations you authorized. They are never bundled into releases or source code. Copying this folder preserves settings and layouts; encrypted credentials are tied to the system/account and may require signing in again on another computer.

Keys stay in memory by default. If you choose **Mémoriser** (Remember), they are encrypted using macOS Keychain or Windows account protection (DPAPI), with no plaintext fallback. The router password is not retained; its session can be. A router session may expire: **Reconnecter** (Reconnect) restores access while retaining cards and positions.

The bundled engine listens only on `127.0.0.1`, using a private session assigned by the desktop application. No account with the application's operator, no public port, no DNS/router changes and no telemetry. Monitoring runs while the application is open. Read requests must only target equipment you are authorized to access.

## A connector is missing

The [v2 contract (French)](docs/CONTRATS.md), [connector guide (French)](docs/CONNECTEUR-MANQUANT.md) and [synthetic example](docs/connecteur-fictif.json) explain how to provide hosts, services, links and observations without depending on a particular VPN, tunnel or hosting provider. Imported JSON files cannot execute commands. Adding a new protocol requires a reader and tests; the interface identifies missing capabilities.

The [English AI adaptation guide](docs/ADAPT-WITH-AI.en.md) explains how to start with the existing generic methods and how to request a new connector.

## Build from source

Node.js 24 and Python 3.13+ are needed only for development. Distributed runtimes use official Python 3.15.2 packages checked by SHA-256. The macOS package's PSF signature is also checked before extraction, without a system installation. Electron 45.6.1 and electron-builder 26.18.0 are pinned.

On macOS, on an APFS volume:

```sh
bash script/build_and_run.sh --verify
```

This builds, checks the local signature and opens the actual bundle. It only closes this development bundle. The project's Run button uses the same script. `--build` builds only; `--debug`, `--logs` and `--telemetry` are diagnostic options.

On Windows, from PowerShell:

```powershell
./script/build_windows.ps1
```

The script creates a separate build workspace in the user cache. Installers are written to its `release` folder. For a universal Mac build, prepare the sources and runtime, then run `npm run dist:mac` from that build workspace. The script signs locally before creating and checking the final DMG.

`tests/test_guided.py` and `tests/test_crypto.py` use synthetic equipment and keys only. `tests/test_universal.py` covers provider-neutral declarations, imports, generic readers and context export. `tests/desktop_smoke.py` checks the native application, bundled engine, system vault and reopening. The workflow runs the same packaged-application checks on Windows and macOS. Check the result for the relevant commit; downloads are published only after both platform jobs succeed.

See the [validation results and limitations (French)](verification/UNIVERSAL-1.1.md) and [machine-readable release report](verification/universal-1.1.json).

## License

Application code is licensed under MIT. React, Lucide, Vite, Electron/Chromium and Python licenses are kept in `licenses/`. Screenshots contain only synthetic data. No account, private server address, device or log from the reference personal installation is included.

## Publish a release

The `Desktop installation checks and release` workflow builds both platforms and verifies encrypted credentials after reopening. Publication requires a manual run with `publish=true`, or a commit on `main` whose message contains `[publish release]`. The publishing job only has write permission to this repository and uses GitHub's ephemeral token. No network credentials, publisher certificate or private server are needed. An existing release is not replaced: increment `package.json.version` before publishing another one.
