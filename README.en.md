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
> Experimental. The UIKit converter has only been tried on small sample projects: review the generated code and compile it before using it.

## Which tool to use

| Your project | Tool | Result |
|---|---|---|
| Xcode app in Swift and UIKit | [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | A `.marep` app, one screen per `UIViewController` |
| Native iOS modules for React Native or Expo | [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | `.mara` modules, a JavaScript bridge and a sample app |

## What is read, language by language

| Source | UIKit converter | React Native / Expo converter |
|---|---|---|
| Swift with UIKit (`.swift`) | Screens, controls and action code | Not intended |
| Swift in an Expo module | Not intended | Functions, events, constants |
| SwiftUI | Listed in the report, not converted | Not converted |
| Objective-C (`.m`, `.mm`, `.h`) | Ignored, without a warning | Exported methods |
| Interface Builder (`.storyboard`, `.xib`) | Controls, connections and navigation | Not read |
| Images (`.xcassets`) | PNG images and the app icon | Images are copied |
| JavaScript, TypeScript | Not read | Not converted: a `.js` bridge is created |
| Translations (`NSLocalizedString`) | Not translated, redo them in `.slpl` | Not translated |

## Installation

### 1. Maratine compiler

You need 64-bit Windows, [Chocolatey](https://chocolatey.org/install) and about 5.5 GB of free space. Download [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (1 GB) into `C:\maratine`, then open PowerShell **as administrator**:

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

The installer asks you to accept the licence agreement. It provides the compiler, `marai`, the standard library and the Shixbook To1 simulator with Slura OS. Then open a new terminal and check with `maratine-cc --version`.

**Already installed?** The package was fixed without changing its name or version. Download it again, then force the reinstall:

```powershell
choco install maratine --pre --force --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

### 2. Visual Studio Code extension

It adds highlighting, diagnostics, completion and hover help for `.mara` files. Download [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix), then run this from its folder:

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

### 3. Migration tools

You need Python 3.9 or later, with no other dependency:

```powershell
git clone https://github.com/vylte-finuka/MaratineKit-Migration
cd MaratineKit-Migration
```

## Convert a UIKit project

Give the Xcode project folder, then the folder where the app should be created:

```powershell
python generate_mara_from_uikit.py "C:\MyProject" "C:\MyApps"
```

| Option | Effect |
|---|---|
| `--name` | App name (defaults to the Xcode project name) |
| `--main` | Class of the first screen |
| `--force` | **Replaces** the app with the same name, including your changes |
| `--strict` | Fails if some code was not translated |
| `--build` | Then compiles with `marai build` |

The folders `Pods`, `Carthage`, `build`, `DerivedData`, `.build`, `.git` and `node_modules` are ignored.

### Files created

```text
MyApp_rapport.md
MyApp.marep/
  Maraset.yaml
  RAbstractallowing.xml
  MyApp.slasset/
  base/
    OEntry.mara
    LAPrevent.mara
    TemplateView.mara
    Ecran<Xxx>.mara
    UIKitTexte.mara
```

| File | Role |
|---|---|
| `Maraset.yaml` | App name, version, icon and permissions |
| `RAbstractallowing.xml` | Authorisation rules |
| `OEntry.mara`, `LAPrevent.mara` | Entry point and life cycle |
| `TemplateView.mara` | Window and switching between screens |
| `Ecran<Xxx>.mara` | One file per screen |
| `UIKitTexte.mara` | Editable text |

### Controls

| UIKit | ShiUI |
|---|---|
| `UILabel` | Label |
| `UIImageView` | Image |
| `UIButton` | Button |
| `UITextField`, `UITextView`, `UISearchBar` | Field |
| `UISwitch` | Toggle |
| `UISlider` | Slider |
| `UIStepper` | Stepper |
| `UISegmentedControl` | Segmented |
| `UIProgressView` | Progress |
| `UITableView` | Row |
| `UIAlertController` | Dialog |

`UITableView` is converted only for a constant array.

### Swift code and Maratine code

| Swift | Maratine |
|---|---|
| `func double(_ n: Int) -> Int { return n * 2 }` | `rel op F_double: [win i32, p_n i32] [ ret (p_n * 2); ];` |
| `let x = 3` | `let x: <i32> = 3;` |
| `var x = 0` | `var x: <i32> = 0;` |
| `if a && b { … } else { … }` | `if (a != 0 && b != 0) [ … ] else [ … ];` |
| `for i in 0..<3 { … }` | `loop (i < 3) [ … i = i + 1; ];` |
| `guard n < 100 else { return }` | `if (n >= 100) [ ret 0; ];` |
| `"Total : \(n)"` | `<DrvManSpec***StrConcat***>("Total : ", <DrvManSpec***IntToStr***>(n))` |
| `UserDefaults.standard.set(n, forKey: "n")` | `<DrvAPIInterCon***PrefSetInt***>("App.n", n)` |

This table is simplified: in the app, a screen's variables are stored in its window state (`WinState`). Decimal numbers are stored in thousandths, and each editable text holds 256 bytes. Alerts, navigation and the clipboard are translated too.

### Finish by hand

A line with no equivalent stays as a `NON TRADUIT` (not translated) comment with its Swift line number. It is also listed, with the reason, in `<App>_rapport.md`. The report is written in French.

1. Open the report and deal with each line.
2. Search for `NON TRADUIT` in `base` and write the matching Maratine code.
3. Redo the layout and colours: controls are stacked in the order they were added.
4. Do not run the tool again with `--force` afterwards: you would lose your changes.

## Translate the app

Text from `NSLocalizedString` and `Localizable.strings` is not carried over. Create a `langs` folder in the app with one file per language, for example `langs/fr-FR.slpl`:

```text
name: fr-FR
keyboard: AZERTY (France)

msgid "New game"
msgstr "Nouvelle partie"
```

Then display the text with `Tr`:

```text
<MaratineKit***SluLang***Core***Tr>("New game")
```

Apps in the Vyft registry use `en-US`, `fr-FR`, `ko-KR`, `zh-CN`, `zh-MO` and `zh-TW`. Slura OS also offers `bn-BD`, `mg-MG`, `nb-NO` and `pt-BR`.

## Create a watch face

A UIKit watch face relies on rotations and timers, which the converter does not translate. Keep the background image and draw the hands with ShiUIWear:

```text
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceInfo>(x, y, side, 300, 2, 0xFF7A3B46, fnt);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceHourDeg>(), (0 - 22), 134, 11, 0xFFB5655C);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceMinuteDeg>(), (0 - 26), 198, 8, 0xFFC27468);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceSecondDeg>(), (0 - 40), 224, 2, 0xFF8C3F4A);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceCap>(x, y, side, 16, 0xFFB5655C);
```

| Function | Use |
|---|---|
| `FaceHand` | Hand: angle, start, length, thickness, colour |
| `FaceCap` | Centre cap |
| `FaceTicks` | Hour or minute marks |
| `FaceText` | Free text |
| `FaceInfo` | `1` battery, `2` date, `3` next alarm, `4` unread messages |
| `IsWatch`, `IsPhone` | Current device mode |

Sizes are measured on a 480-point grid. The face opens as an app: ShiClock does not yet let you choose it as the system watch face.

## Compile

```powershell
cd "C:\MyApps\MyApp.marep"
marai build
```

| Option | Effect |
|---|---|
| `--arch=arm64` | For a Slura device |
| `--arch=x64` | For development and testing |
| `-O` | Turns on optimisations |
| `--out-dir=<folder>` | Output folder |
| `--verbose` | Shows details |

## Try it on the simulator

From the app folder:

```powershell
marai debug connect
marai debug connect <PIN>
marai debug start --log
marai debug stop
```

The first `connect` opens the simulator and shows a PIN code to pass to the second one. `start` compiles the app and then opens it, and `--log` shows the log.

| `marai debug` command | Effect |
|---|---|
| `screenshot capture.png` | Captures the screen |
| `tap X Y` | Taps a point |
| `swipe X1 Y1 X2 Y2` | Swipes |
| `text "..."` | Types text |
| `key enter` | Presses a key |
| `stop --keep-simulator` | Closes only the app |
| `disconnect` | Removes the pairing |

| Simulator key | Position |
|---|---|
| F1 | Closed |
| F2 | Laptop |
| F3 | Tent |
| F4 | Tablet |
| F11 | Phone |
| F12 | Watch |

## Convert React Native or Expo modules

Install the project's npm packages first, then run:

```powershell
python generate_mara_from_swift_v3.py "C:\MyProject\node_modules" "$env:MARATINE_STDLIB" "C:\MyApps" --react-native
```

| Option | Sample app created |
|---|---|
| `--react-native` | `ShiDialer.marep` |
| `--expo` | `ShiDialerExpo.marep` |
| `--all` or none | Both |

> [!CAUTION]
> A sample app already in the output folder is **replaced**.

Each converted package gets a `slura` folder:

```text
node_modules/<package>/slura/
  Maraset.yaml
  RAbstractallowing.xml
  <package>.marep
  base/<Module>.mara
  base/OEntry_<module>.mara
  bridge/<module>Bridge.js
```

The `<package>.marep` file is a descriptor, not a compiled app. The summary is written to `mara_generation_report.json` in the current folder. Reinstalling `node_modules` deletes the `slura` folders, so keep a copy.

## Publish on ShiMarket

ShiMarket only installs packages signed with Vyft Ltd's private key. You can therefore try a package you compiled on the simulator, but not install it from a registry. Published apps are in [`vyft_ltd_registry`](https://github.com/vylte-finuka/vyft_ltd_registry).

## Troubleshooting

| Problem | Solution |
|---|---|
| The simulator stays stuck on `[S]` | Download the Maratine package again and reinstall with `--force` |
| Slura says the app is not responding | Choose to wait: the simulator is slow |
| ShiLooker no longer opens after `debug start` | Restart the simulator |
| `MaratineKit base n'existe pas` (library folder not found) | Open a new terminal and check `$env:MARATINE_STDLIB` |
| `aucun UIViewController ni storyboard trouvé` (no screen found) | The project uses SwiftUI or Objective-C, or the folder is wrong |
| `existe déjà` (already exists) | Choose another name with `--name`, or `--force` to replace it |

## Limits

- Auto Layout constraints, background colours, rounded corners and animations are not reproduced.
- Networking, camera, maps, web views, dates and timers are not translated.
- No equivalent: `MKMapView`, `WKWebView`, `UIDatePicker`, `UIPickerView`, `UICollectionView`, `UIActivityIndicatorView`, `UIPageControl`, `UIColorWell`, `AVPlayerLayer`, `ARSCNView`.
- A converted UIKit app has 50 state values.
- `UserDefaults`: only integers and booleans are kept.
- React Native and Expo modules call functions that Slura does not all provide: these still have to be written.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
