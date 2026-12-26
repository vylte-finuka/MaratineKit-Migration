<div align="center">

<img src="assets/maratine.png" alt="Maratine" width="180">

# MaratineKit Migration

**Turn Swift projects into Maratine apps for Slura OS**

![Maratine](https://img.shields.io/badge/Maratine-0.1.0--beta-FFCA9B?style=flat-square)
![Slura OS](https://img.shields.io/badge/Slura%20OS-.marep-7699CE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Swift](https://img.shields.io/badge/Swift-UIKit-F05138?style=flat-square&logo=swift&logoColor=white)

[Français](README.md) · **English** · [繁體中文（澳門）](README.zh-MO.md) · [Malagasy](README.mg.md) · [한국어](README.ko.md) · [বাংলা](README.bn.md)

</div>

---

> [!WARNING]
> Experimental. The UIKit converter has not been tried on a real project yet: review the generated code and compile it before using it.

## The tools

| Script | Starting point | Result |
|---|---|---|
| [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | Xcode project in Swift and UIKit, without Expo or React Native | A `.marep` app with one screen per `UIViewController` |
| [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | Native iOS npm packages (React Native, Expo) | `.mara` modules, a JavaScript bridge and app skeletons |

## Installation

### 1. Maratine compiler

You need 64-bit Windows, [Chocolatey](https://chocolatey.org/install) and about 5.5 GB of free space. Download [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (1 GB) into `C:\maratine`, then open PowerShell **as administrator**:

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

The installer asks you to accept the licence agreement. Then open a new terminal and check with `maratine-cc --version`.

### 2. Visual Studio Code extension

Highlighting, diagnostics, completion and hover for `.mara` files. Download [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix), then run this from its folder:

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

## Convert a UIKit project

```powershell
python generate_mara_from_uikit.py "C:\MonProjet" "C:\MesApps"
```

| Option | Effect |
|---|---|
| `--name` | App name (defaults to the Xcode project name) |
| `--main` | Class of the first screen |
| `--force` | Replaces an app with the same name |
| `--strict` | Fails if some code was not translated |
| `--build` | Then compiles with `marai build` |

Each UIKit control becomes a ShiUI kit control:

| UIKit | ShiUI |
|---|---|
| `UILabel`, `UIImageView` | Label, Image |
| `UIButton` | Button |
| `UITextField`, `UITextView`, `UISearchBar` | Field |
| `UISwitch` | Toggle |
| `UISlider` | Slider |
| `UIStepper` | Stepper |
| `UISegmentedControl` | Segmented |
| `UIProgressView` | Progress |
| `UITableView` | Row |
| `UIAlertController` | Dialog |

Action code is translated too: variables, conditions, loops, functions, alerts and navigation. A line with no equivalent stays as a `NON TRADUIT` (not translated) comment and is listed with its reason in `<App>_rapport.md`. The report is written in French.

## Convert React Native or Expo modules

```powershell
python generate_mara_from_swift_v3.py "C:\MonProjet\node_modules" "$env:MARATINE_STDLIB" "C:\MesApps" --react-native
```

The script writes a `slura` folder inside each package in `node_modules`. It also creates a sample app, `ShiDialer.marep` (`--react-native`) or `ShiDialerExpo.marep` (`--expo`), and **replaces any existing one** in the output folder.

## Limits

- Auto Layout constraints are not reproduced: controls are stacked in the order they were added.
- SwiftUI screens are reported, not converted.
- Networking, camera, maps, web views and timers are not translated.
- A converted UIKit app has 50 state values.
- Generated React Native modules call functions that Slura does not all provide: these still have to be implemented.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
