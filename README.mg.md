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
> Dika andrana ity. Tamin'ny tetikasa ohatra kely ihany no nosedraina ny mpanova UIKit: avereno jerena sy atambaro (compile) ny kaody vokarina alohan'ny hampiasana azy.

## Fitaovana hofidina

| Ny tetikasanao | Fitaovana | Vokatra |
|---|---|---|
| Rindranasa Xcode amin'ny Swift sy UIKit | [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | Rindranasa `.marep`, efijery iray isaky ny `UIViewController` |
| Modely iOS ho an'ny React Native na Expo | [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | Modely `.mara`, tetezana JavaScript ary rindranasa modely |

## Izay vakina, isaky ny fiteny

| Loharano | Mpanova UIKit | Mpanova React Native / Expo |
|---|---|---|
| Swift miaraka amin'ny UIKit (`.swift`) | Efijery, fanaraha-maso ary kaodin'ny asa | Tsy natao ho amin'izany |
| Swift ao amin'ny modely Expo | Tsy natao ho amin'izany | Asa, hetsika, sanda raikitra |
| SwiftUI | Voatanisa ao amin'ny tatitra, tsy ovaina | Tsy ovaina |
| Objective-C (`.m`, `.mm`, `.h`) | Tsy jerena, tsy misy fampandrenesana | Ireo fomba naondrana |
| Interface Builder (`.storyboard`, `.xib`) | Fanaraha-maso, rohy ary fifindrana efijery | Tsy vakina |
| Sary (`.xcassets`) | Sary PNG sy kisarin'ny rindranasa | Adika ny sary |
| JavaScript, TypeScript | Tsy vakina | Tsy ovaina: misy tetezana `.js` foronina |
| Dikanteny (`NSLocalizedString`) | Tsy ovaina, averina amin'ny `.slpl` | Tsy ovaina |

## Fametrahana

### 1. Mpanambatra (compilateur) Maratine

Mila Windows 64 bits, [Chocolatey](https://chocolatey.org/install) ary toerana malalaka 5,5 Go eo ho eo. Alaivo ny [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (1 Go) ary ataovy ao amin'ny `C:\maratine`, dia sokafy **amin'ny maha-mpitantana** (administrateur) ny PowerShell:

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

Mangataka ny hanekena ny fifanarahana momba ny lisansa ny fametrahana. Ao anatin'ny fonosana ny mpanambatra, ny `marai`, ny tahirin-kaody fototra ary ny simulateur Shixbook To1 miaraka amin'ny Slura OS. Sokafy avy eo ny terminal vaovao ary hamarino amin'ny `maratine-cc --version`.

**Efa voapetraka ve?** Nahitsy ny fonosana nefa tsy niova ny anarany sy ny laharany. Alaivo indray izy, dia tereo ny famerenana ny fametrahana:

```powershell
choco install maratine --pre --force --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

### 2. Fanitarana Visual Studio Code

Manome loko, fitiliana hadisoana, famenoana ho azy ary fanazavana ho an'ny rakitra `.mara`. Alaivo ny [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix), dia alefaso ao amin'ny lahatahiry misy azy:

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

### 3. Fitaovana fanovana

Mila Python 3.9 na vaovao kokoa, tsy misy zavatra hafa ilaina:

```powershell
git clone https://github.com/vylte-finuka/MaratineKit-Migration
cd MaratineKit-Migration
```

## Hanova tetikasa UIKit

Omeo ny lahatahirin'ny tetikasa Xcode, avy eo ny lahatahiry hamoronana ny rindranasa:

```powershell
python generate_mara_from_uikit.py "C:\MonProjet" "C:\MesApps"
```

| Safidy | Vokany |
|---|---|
| `--name` | Anaran'ny rindranasa (raha tsy voafaritra: ny an'ny tetikasa Xcode) |
| `--main` | Kilasin'ny efijery voalohany |
| `--force` | **Manolo** ny rindranasa mitovy anarana, anisan'izany ny fanovana nataonao |
| `--strict` | Tsy mahomby raha misy kaody tsy voadika |
| `--build` | Manambatra avy eo amin'ny `marai build` |

Tsy jerena ny lahatahiry `Pods`, `Carthage`, `build`, `DerivedData`, `.build`, `.git` ary `node_modules`.

### Rakitra foronina

```text
MonApp_rapport.md
MonApp.marep/
  Maraset.yaml
  RAbstractallowing.xml
  MonApp.slasset/
  base/
    OEntry.mara
    LAPrevent.mara
    TemplateView.mara
    Ecran<Xxx>.mara
    UIKitTexte.mara
```

| Rakitra | Anjara asa |
|---|---|
| `Maraset.yaml` | Anarana, laharana, kisary ary alalan'ny rindranasa |
| `RAbstractallowing.xml` | Fitsipika momba ny alalana |
| `OEntry.mara`, `LAPrevent.mara` | Fidirana sy tsingerim-piainana |
| `TemplateView.mara` | Varavarankely sy fifindrana efijery |
| `Ecran<Xxx>.mara` | Rakitra iray isaky ny efijery |
| `UIKitTexte.mara` | Soratra azo ovaina |

### Fanaraha-maso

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

Tabilao tsy miova ihany no voova ho an'ny `UITableView`.

### Kaody Swift sy kaody Maratine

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

Notsorina ity tabilao ity: ao amin'ny rindranasa, ny miovan'ny (variables) efijery dia voatahiry ao amin'ny toe-javatry ny varavarankely (`WinState`). Tehirizina amin'ny ampaharivony ny isa misy faingo, ary 256 octets no fetran'ny soratra azo ovaina tsirairay. Adika koa ny fampandrenesana, ny fifindrana efijery ary ny presse-papiers.

### Hamita an-tanana

Ny andalana tsy misy mitovy aminy dia mijanona ho fanamarihana `NON TRADUIT` (tsy voadika), miaraka amin'ny laharan'ny andalana Swift. Voatanisa miaraka amin'ny antony koa izy ao amin'ny `<App>_rapport.md`. Amin'ny teny frantsay ny tatitra.

1. Sokafy ny tatitra ary karakarao ny andalana tsirairay.
2. Tadiavo ny `NON TRADUIT` ao amin'ny `base` ary soraty ny kaody Maratine mifanaraka aminy.
3. Amboary indray ny fandaharana sy ny loko: mifanongoa araka ny filaharan'ny nampidirana azy ny fanaraha-maso.
4. Aza averina alefa amin'ny `--force` ny fitaovana aorian'izay: ho very ny fanovana nataonao.

## Handika ny rindranasa

Tsy raisina ny soratra ao amin'ny `NSLocalizedString` sy `Localizable.strings`. Mamoròna lahatahiry `langs` ao amin'ny rindranasa, rakitra iray isaky ny fiteny, ohatra `langs/fr-FR.slpl`:

```text
name: fr-FR
keyboard: AZERTY (France)

msgid "New game"
msgstr "Nouvelle partie"
```

Asehoy amin'ny `Tr` avy eo ny soratra:

```text
<MaratineKit***SluLang***Core***Tr>("New game")
```

Mampiasa `en-US`, `fr-FR`, `ko-KR`, `zh-CN`, `zh-MO` ary `zh-TW` ny rindranasa ao amin'ny rejisitra Vyft. Manolotra `bn-BD`, `mg-MG`, `nb-NO` ary `pt-BR` koa ny Slura OS.

## Hamorona tarehin'ny famantaranandro

Miankina amin'ny fihodinana sy ny famantaram-potoana (timers) ny tarehin'ny famantaranandro UIKit, ary tsy adikan'ny mpanova ireo. Tazony ny sary ambadika ary sorito amin'ny ShiUIWear ny fanjaitra:

```text
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceInfo>(x, y, side, 300, 2, 0xFF7A3B46, fnt);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceHourDeg>(), (0 - 22), 134, 11, 0xFFB5655C);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceMinuteDeg>(), (0 - 26), 198, 8, 0xFFC27468);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceSecondDeg>(), (0 - 40), 224, 2, 0xFF8C3F4A);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceCap>(x, y, side, 16, 0xFFB5655C);
```

| Asa | Fampiasana |
|---|---|
| `FaceHand` | Fanjaitra: zoro, fiandohana, halava, hateviny, loko |
| `FaceCap` | Ivo |
| `FaceTicks` | Mariky ny ora na minitra |
| `FaceText` | Soratra malalaka |
| `FaceInfo` | `1` bateria, `2` daty, `3` fanairana manaraka, `4` hafatra tsy voavaky |
| `IsWatch`, `IsPhone` | Fomba ampiasan'ny fitaovana amin'izao |

Refesina amin'ny tamba-tsipika misy teboka 480 ny habe. Misokatra toy ny rindranasa ilay tarehy: tsy mbola azo fidina ao amin'ny ShiClock ho tarehin'ny rafitra.

## Hanambatra (compile)

```powershell
cd "C:\MesApps\MonApp.marep"
marai build
```

| Safidy | Vokany |
|---|---|
| `--arch=arm64` | Ho an'ny fitaovana Slura |
| `--arch=x64` | Ho an'ny fampandrosoana sy fitsapana |
| `-O` | Mampandeha ny fanatsarana |
| `--out-dir=<lahatahiry>` | Lahatahiry fivoahana |
| `--verbose` | Mampiseho ny antsipiriany |

## Hanandrana amin'ny simulateur

Ao amin'ny lahatahirin'ny rindranasa:

```powershell
marai debug connect
marai debug connect <PIN>
marai debug start --log
marai debug stop
```

Ny `connect` voalohany no manokatra ny simulateur sy mampiseho kaody PIN, izay omena ny faharoa. Manambatra ny rindranasa dia manokatra azy ny `start`, ary mampiseho ny diary ny `--log`.

| Baiko `marai debug` | Vokany |
|---|---|
| `screenshot capture.png` | Maka sary ny efijery |
| `tap X Y` | Mikasika teboka iray |
| `swipe X1 Y1 X2 Y2` | Manosika |
| `text "..."` | Manoratra |
| `key enter` | Manindry bokotra |
| `stop --keep-simulator` | Manidy ny rindranasa ihany |
| `disconnect` | Manala ny fampifandraisana |

| Bokotry ny simulateur | Endrika |
|---|---|
| F1 | Mikatona |
| F2 | Solosaina azo entina |
| F3 | Tranolay |
| F4 | Takelaka |
| F11 | Finday |
| F12 | Famantaranandro |

## Hanova modely React Native na Expo

Apetraho aloha ny fonosana npm an'ny tetikasa, avy eo alefaso:

```powershell
python generate_mara_from_swift_v3.py "C:\MonProjet\node_modules" "$env:MARATINE_STDLIB" "C:\MesApps" --react-native
```

| Safidy | Rindranasa modely foronina |
|---|---|
| `--react-native` | `ShiDialer.marep` |
| `--expo` | `ShiDialerExpo.marep` |
| `--all` na tsy misy safidy | Izy roa |

> [!CAUTION]
> **Soloina** ny rindranasa modely efa ao amin'ny lahatahiry fivoahana.

Mahazo lahatahiry `slura` ny fonosana voaova tsirairay:

```text
node_modules/<package>/slura/
  Maraset.yaml
  RAbstractallowing.xml
  <package>.marep
  base/<Module>.mara
  base/OEntry_<module>.mara
  bridge/<module>Bridge.js
```

Famaritana fotsiny ny rakitra `<package>.marep`, fa tsy rindranasa voatambatra. Soratana ao amin'ny `mara_generation_report.json`, ao amin'ny lahatahiry misy anao, ny famintinana. Mamafa ny lahatahiry `slura` ny famerenana mametraka ny `node_modules`: mitahiriza dika mitovy.

## Hamoaka ao amin'ny ShiMarket

Ny fonosana voasonia amin'ny fanalahidy manokan'ny Vyft Ltd ihany no apetraky ny ShiMarket. Azo andramana amin'ny simulateur àry ny fonosana natambatrao, fa tsy azo apetraka avy amin'ny rejisitra. Ao amin'ny [`vyft_ltd_registry`](https://github.com/vylte-finuka/vyft_ltd_registry) ny rindranasa efa navoaka.

## Raha misy olana

| Olana | Vahaolana |
|---|---|
| Mijanona eo amin'ny `[S]` ny simulateur | Alaivo indray ny fonosana Maratine ary avereno apetraka amin'ny `--force` |
| Milaza ny Slura fa tsy mamaly ny rindranasa | Safidio ny miandry: miadana ny simulateur |
| Tsy misokatra intsony ny ShiLooker aorian'ny `debug start` | Avereno alefa ny simulateur |
| `MaratineKit base n'existe pas` (tsy hita ny lahatahirin'ny tahirin-kaody) | Sokafy ny terminal vaovao ary hamarino ny `$env:MARATINE_STDLIB` |
| `aucun UIViewController ni storyboard trouvé` (tsy misy efijery hita) | SwiftUI na Objective-C ny tetikasa, na diso ny lahatahiry |
| `existe déjà` (efa misy) | Misafidiana anarana hafa amin'ny `--name`, na `--force` hanoloana azy |

## Fetra

- Tsy averina ny fepetra Auto Layout, ny loko ambadika, ny zoro boribory ary ny sary mihetsika.
- Tsy adika ny tambajotra, fakan-tsary, sarintany, pejy web, daty ary timers.
- Tsy misy mitovy aminy: `MKMapView`, `WKWebView`, `UIDatePicker`, `UIPickerView`, `UICollectionView`, `UIActivityIndicatorView`, `UIPageControl`, `UIColorWell`, `AVPlayerLayer`, `ARSCNView`.
- Manana sanda 50 ho an'ny toe-javatra (état) ny rindranasa UIKit voaova.
- `UserDefaults`: ny isa feno sy ny booléen ihany no voatahiry.
- Miantso asa izay tsy omen'ny Slura rehetra ny modely React Native sy Expo: mbola mila soratana ireo.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
