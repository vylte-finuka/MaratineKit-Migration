<div align="center">

<img src="assets/maratine.png" alt="Maratine" width="180">

# MaratineKit Migration

**Hanova ny tetikasa Swift ho rindranasa Maratine ho an'ny Slura OS**

![Maratine](https://img.shields.io/badge/Maratine-0.1.0--beta-FFCA9B?style=flat-square)
![Slura OS](https://img.shields.io/badge/Slura%20OS-.marep-7699CE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Swift](https://img.shields.io/badge/Swift-UIKit-F05138?style=flat-square&logo=swift&logoColor=white)

[Français](README.md) · [English](README.en.md) · [繁體中文（澳門）](README.zh-MO.md) · **Malagasy** · [한국어](README.ko.md) · [বাংলা](README.bn.md)

</div>

---

> [!WARNING]
> Dika andrana ity. Tamin'ny tetikasa ohatra kely ihany no nosedraina ny mpanova UIKit, fa tsy mbola tamin'ny tetikasa tena izy: avereno jerena sy atambaro (compile) ny kaody vokarina alohan'ny hampiasana azy.

## Ireo fitaovana

| Script | Fiaingana | Vokatra |
|---|---|---|
| [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | Tetikasa Xcode amin'ny Swift sy UIKit (`.swift`, `.storyboard`, `.xib`, `.xcassets`), tsy misy Expo na React Native | Rindranasa `.marep`, efijery iray isaky ny `UIViewController` |
| [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | Fonosana npm iOS (React Native, Expo) | Modely `.mara`, tetezana JavaScript ary fototra rindranasa |

## Fametrahana

### 1. Mpanambatra (compilateur) Maratine

Mila Windows 64 bits, [Chocolatey](https://chocolatey.org/install) ary toerana malalaka 5,5 Go eo ho eo. Alaivo ny [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (1 Go) ary ataovy ao amin'ny `C:\maratine`, dia sokafy **amin'ny maha-mpitantana** (administrateur) ny PowerShell:

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

Ao anatin'ny fonosana ny mpanambatra, ny `marai`, ny tahirin-kaody fototra ary ny simulateur Shixbook To1 miaraka amin'ny Slura OS.

Mangataka ny hanekena ny fifanarahana momba ny lisansa ny fametrahana. Sokafy avy eo ny terminal vaovao ary hamarino amin'ny `maratine-cc --version`.

### 2. Fanitarana Visual Studio Code

Loko, fitiliana hadisoana, famenoana ho azy ary fanazavana ho an'ny rakitra `.mara`. Alaivo ny [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix), dia alefaso ao amin'ny lahatahiry misy azy:

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

## Hanova tetikasa UIKit

```powershell
python generate_mara_from_uikit.py "C:\MonProjet" "C:\MesApps"
```

| Safidy | Vokany |
|---|---|
| `--name` | Anaran'ny rindranasa (raha tsy voafaritra: ny an'ny tetikasa Xcode) |
| `--main` | Kilasin'ny efijery voalohany |
| `--force` | Manolo ny rindranasa mitovy anarana |
| `--strict` | Tsy mahomby raha misy kaody tsy voadika |
| `--build` | Manambatra avy eo amin'ny `marai build` |

Ny fanaraha-maso UIKit tsirairay dia lasa fanaraha-maso ao amin'ny kit ShiUI:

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
| `UITableView` | Row (tabilao tsy miova ihany) |
| `UIAlertController` | Dialog |

Adika koa ny kaodin'ny asa: miova (variables), fepetra, tadivavarana, asa (fonctions), fampandrenesana ary fifindrana efijery. Ny andalana tsy misy mitovy aminy dia mijanona ho fanamarihana `NON TRADUIT` (tsy voadika) ary voatanisa miaraka amin'ny antony ao amin'ny `<App>_rapport.md`. Amin'ny teny frantsay ny tatitra.

## Hanandrana ny rindranasa amin'ny simulateur

Miaraka amin'ny fonosana Maratine ny simulateur. Ao amin'ny lahatahirin'ny rindranasa:

```powershell
cd "C:\MesApps\MonApp.marep"
marai build
marai debug connect
marai debug connect <PIN>
marai debug start
marai debug stop
```

Ny `connect` voalohany no manokatra ny simulateur sy mampiseho kaody PIN, izay omena ny faharoa. Miadana ny simulateur: raha milaza ny Slura fa tsy mamaly ny rindranasa, safidio ny miandry.

## Hanova modely React Native na Expo

```powershell
python generate_mara_from_swift_v3.py "C:\MonProjet\node_modules" "$env:MARATINE_STDLIB" "C:\MesApps" --react-native
```

Manoratra lahatahiry `slura` ao anatin'ny fonosana tsirairay ao amin'ny `node_modules` ny script. Mamorona rindranasa modely koa izy, `ShiDialer.marep` (`--react-native`) na `ShiDialerExpo.marep` (`--expo`), ary **manolo izay efa misy** ao amin'ny lahatahiry fivoahana.

Raha tsy asiana `--react-native` na `--expo`, dia samy foronina ireo rindranasa modely roa. Soratana ao amin'ny `mara_generation_report.json`, ao amin'ny lahatahiry misy anao, ny famintinana. Ny rakitra `.marep` ao amin'ny lahatahiry `slura` tsirairay dia famaritana fotsiny, fa tsy rindranasa voatambatra.

## Fetra

- Tsy averina ny fepetra Auto Layout: mifanongoa araka ny filaharan'ny nampidirana azy ny fanaraha-maso.
- Tanisaina fotsiny ny efijery SwiftUI, tsy ovaina.
- Tsy adika ny tambajotra, fakan-tsary, sarintany, pejy web ary famantaranandro (timers).
- Manana sanda 50 ho an'ny toe-javatra (état) ny rindranasa UIKit voaova.
- Miantso asa izay tsy omen'ny Slura rehetra ny modely React Native vokarina: mbola mila soratana ireo.
- `UserDefaults`: ny isa feno sy ny booléen ihany no voatahiry.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
