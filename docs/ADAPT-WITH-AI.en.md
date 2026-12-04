# Adapt Réseau maison with your AI

[Français](ADAPTER-AVEC-UNE-IA.md) · **English** · [README](../README.en.md)

The application is open source under the MIT license. You can modify it, add connectors and build your own version. The DMG and installer do not prevent users from modifying the project. The local engine requires an authenticated session to protect your data; this does not restrict changes to the source code.

The interface is currently in French. The labels below identify the controls to use.

## Start without writing code

In **Connexions et réglages → Votre matériel et vos services** (Connections and settings → Your equipment and services), add sites, routers, networks, devices, servers, applications, VPNs, tunnels and relays. Provider names are free text. Choose the actual relationships; you can edit them later. Declared configuration does not become a live measurement.

Generic readers are available through **Ajouter une lecture** (Add a reader):

| Method | Use | What it does not prove |
| --- | --- | --- |
| HTTP(S) | Check an application at a specific address, including a path | Traffic, accounts or active users |
| TCP | Check a specific port at an IP you choose | Full application health |
| DNS | Check a valid UDP DNS response and TCP availability | Blocking every advertisement or the quality of the whole Internet connection |
| Local neighbor cache | Find addresses already known to this computer, on Mac/Windows | Complete router inventory, current presence, owner or Wi-Fi association |
| CSV / JSON list | Import any provider's export using selected fields | Live updates; presence from a one-time import stays unknown |
| JSON API | Refresh a list through GET using a mapping or a v2 document | Access to unavailable private APIs or proprietary protocols |

The JSON reader supports no authentication, Bearer, HTTP Basic or a custom authentication header. Keys stay in memory by default, or in the system vault if you ask to remember them. No keys in the URL, no redirects, no scripts or expressions executed by the mapping. Remote services must use HTTPS; for local HTTP, use a private IP or localhost.

For a JSON list, specify its location and field paths. Paths use JSON Pointer: `/data/devices` selects a list; `/name` reads a field in each row; `~1` represents `/` in a field name and `~0` represents `~`. For CSV, `/Name` reads the `Name` column. A stable ID is required; other fields are optional. Unselected fields and keys are not retained.

IDs remain stable while the source and supplied ID stay the same. The reader does not merge devices merely because they share a name or IP. Renaming a device does not automatically identify its owner.

## Give an AI the context

Under **Adapter avec mon IA** (Adapt with my AI), download the context if you want to share the declared map's names, addresses and relationships. The application asks for consent and only downloads a local file. It does not send it to a model. This context excludes vault keys, cookies, passwords, browsing logs and credential-file paths. It is not a restorable credentials backup. Review it before sharing it with an external service.

Give your AI the repository or source archive, the prompt below and, optionally, this context. An assistant without file tools can guide you; an agent with the necessary tools can perform the authorized adaptation. You can also provide the [adaptation skill](../skills/adapter-reseau/SKILL.md), whose instructions are in French, or install its folder as a skill in your tool. Other AI tools can use its contents as instructions.

## Prompt to copy

> Adapt Réseau maison Local to my network within the scope I authorize. The repository is https://github.com/wirdman03/reseau-maison. Read README.en.md, docs/ADAPT-WITH-AI.en.md and skills/adapter-reseau/SKILL.md. First identify the equipment, hosts and useful measurements from the information I provide. Use the existing generic objects and readers before writing a new reader. Do not require any particular router brand, VPN, tunnel, relay or hosting provider. Preserve my entity IDs and layout. If a source is missing, check its read interface in current official documentation, explain the access needed, and add an appropriate connector or offer an import. Leave missing data unknown. Keep secrets in local forms/vaults and do not display them. Authorization already given covers the necessary operations within that scope; ask before introducing access or changes outside it. Do not change my DNS, routes, accounts or other services unless I request that work. Test the adaptation with synthetic data and report the results and actual limitations.

## Add a missing protocol

Read the [v2 contract (French)](CONTRATS.md) and [connector guide (French)](CONNECTEUR-MANQUANT.md). The contract describes roles, links, provenance and measurements without choosing a provider's technology. An existing JSON API can often be configured through the interface. A different protocol needs an explicit reader in the code, simulator tests and a rebuilt application. It is not executed automatically from an imported file.

Configuration is stored in the user folder listed in the [README](../README.en.md#data-and-credentials). Use the interface for ordinary changes. If a file must be edited, close the application, keep a backup and preserve existing IDs and `vault:` references. Do not copy encrypted credentials into the repository. Modifying an API does not grant access to equipment; the user must own the required accounts or have permission to use them.

Verify an adaptation with Python and Node tests, a synthetic source whose data changes, interruption/recovery, absence of keys in public files, and reopening with configuration preserved. Passing a synthetic test does not certify every firmware version on the market.
