<div align="center">

<img src="assets/maratine.png" alt="Maratine" width="180">

# MaratineKit Migration

**Convertir des projets Swift en apps Maratine pour Slura OS**

![Maratine](https://img.shields.io/badge/Maratine-0.1.0--beta-FFCA9B?style=flat-square)
![Slura OS](https://img.shields.io/badge/Slura%20OS-.marep-7699CE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Swift](https://img.shields.io/badge/Swift-UIKit-F05138?style=flat-square&logo=swift&logoColor=white)

**Français** · [English](README.en.md) · [繁體中文（澳門）](README.zh-MO.md) · [Malagasy](README.mg.md) · [한국어](README.ko.md) · [বাংলা](README.bn.md)

</div>

---

> [!WARNING]
> Version expérimentale. Le convertisseur UIKit n'a été essayé que sur de petits projets d'exemple : relisez le code produit et compilez-le avant de l'utiliser.

## Quel outil choisir

| Votre projet | Outil | Résultat |
|---|---|---|
| App Xcode en Swift et UIKit | [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | Une app `.marep`, un écran par `UIViewController` |
| Modules natifs iOS de React Native ou Expo | [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | Modules `.mara`, pont JavaScript et app modèle |

## Ce qui est lu, langage par langage

| Source | Convertisseur UIKit | Convertisseur React Native / Expo |
|---|---|---|
| Swift avec UIKit (`.swift`) | Écrans, contrôles et code des actions | Non prévu |
| Swift d'un module Expo | Non prévu | Fonctions, événements, constantes |
| SwiftUI | Signalé dans le rapport, pas converti | Non converti |
| Objective-C (`.m`, `.mm`, `.h`) | Ignoré, sans avertissement | Méthodes exportées |
| Interface Builder (`.storyboard`, `.xib`) | Contrôles, liens et navigation | Non lu |
| Images (`.xcassets`) | Images PNG et icône de l'app | Images copiées |
| JavaScript, TypeScript | Non lu | Non converti : un pont `.js` est créé |
| Traductions (`NSLocalizedString`) | Non traduit, à refaire en `.slpl` | Non traduit |

## Installation

### 1. Compilateur Maratine

Il faut Windows 64 bits, [Chocolatey](https://chocolatey.org/install) et environ 5,5 Go libres. Téléchargez [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (1 Go) dans `C:\maratine`, puis ouvrez PowerShell **en administrateur** :

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

L'installation demande d'accepter le contrat de licence. Elle fournit le compilateur, `marai`, la bibliothèque standard et le simulateur du Shixbook To1 avec Slura OS. Ouvrez ensuite un nouveau terminal et vérifiez avec `maratine-cc --version`.

**Déjà installé ?** Le paquet a été corrigé sans changer de nom ni de version. Téléchargez-le de nouveau, puis forcez la réinstallation :

```powershell
choco install maratine --pre --force --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

### 2. Extension Visual Studio Code

Elle apporte la coloration, les diagnostics, la complétion et l'aide au survol des fichiers `.mara`. Téléchargez [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix), puis lancez depuis son dossier :

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

### 3. Outils de migration

Il faut Python 3.9 ou plus récent, sans autre dépendance :

```powershell
git clone https://github.com/vylte-finuka/MaratineKit-Migration
cd MaratineKit-Migration
```

## Convertir un projet UIKit

Donnez le dossier du projet Xcode, puis le dossier où créer l'app :

```powershell
python generate_mara_from_uikit.py "C:\MonProjet" "C:\MesApps"
```

| Option | Effet |
|---|---|
| `--name` | Nom de l'app (par défaut, celui du projet Xcode) |
| `--main` | Classe du premier écran |
| `--force` | **Remplace** l'app du même nom, modifications comprises |
| `--strict` | Échoue s'il reste du code non traduit |
| `--build` | Compile ensuite avec `marai build` |

Les dossiers `Pods`, `Carthage`, `build`, `DerivedData`, `.build`, `.git` et `node_modules` sont ignorés.

### Fichiers créés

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

| Fichier | Rôle |
|---|---|
| `Maraset.yaml` | Nom, version, icône et permissions de l'app |
| `RAbstractallowing.xml` | Règles d'autorisation |
| `OEntry.mara`, `LAPrevent.mara` | Entrée et cycle de vie |
| `TemplateView.mara` | Fenêtre et passage d'un écran à l'autre |
| `Ecran<Xxx>.mara` | Un fichier par écran |
| `UIKitTexte.mara` | Textes modifiables |

### Contrôles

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

`UITableView` n'est converti que pour un tableau constant.

### Code Swift et code Maratine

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

Ce tableau est simplifié : dans l'app, les variables d'un écran sont rangées dans l'état de sa fenêtre (`WinState`). Les nombres décimaux sont enregistrés en millièmes et chaque texte modifiable tient sur 256 octets. Alertes, navigation et presse-papiers sont aussi traduits.

### Terminer à la main

Une ligne sans équivalent reste en commentaire `NON TRADUIT`, avec son numéro de ligne Swift. Elle figure aussi, avec sa raison, dans `<App>_rapport.md`.

1. Ouvrez le rapport et traitez chaque ligne.
2. Cherchez `NON TRADUIT` dans `base` et écrivez le code Maratine correspondant.
3. Reprenez la disposition et les couleurs : les contrôles sont empilés dans l'ordre d'ajout.
4. Ne relancez pas l'outil avec `--force` ensuite : vos modifications seraient perdues.

## Traduire l'app

Les textes de `NSLocalizedString` et de `Localizable.strings` ne sont pas repris. Créez un dossier `langs` dans l'app, avec un fichier par langue, par exemple `langs/fr-FR.slpl` :

```text
name: fr-FR
keyboard: AZERTY (France)

msgid "New game"
msgstr "Nouvelle partie"
```

Affichez ensuite le texte avec `Tr` :

```text
<MaratineKit***SluLang***Core***Tr>("New game")
```

Les apps du registre Vyft utilisent `en-US`, `fr-FR`, `ko-KR`, `zh-CN`, `zh-MO` et `zh-TW`. Slura OS propose aussi `bn-BD`, `mg-MG`, `nb-NO` et `pt-BR`.

## Créer un cadran de montre

Un cadran UIKit repose sur des rotations et des minuteries, que le convertisseur ne traduit pas. Gardez l'image de fond et dessinez les aiguilles avec ShiUIWear :

```text
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceInfo>(x, y, side, 300, 2, 0xFF7A3B46, fnt);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceHourDeg>(), (0 - 22), 134, 11, 0xFFB5655C);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceMinuteDeg>(), (0 - 26), 198, 8, 0xFFC27468);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceSecondDeg>(), (0 - 40), 224, 2, 0xFF8C3F4A);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceCap>(x, y, side, 16, 0xFFB5655C);
```

| Fonction | Usage |
|---|---|
| `FaceHand` | Aiguille : angle, départ, longueur, épaisseur, couleur |
| `FaceCap` | Axe central |
| `FaceTicks` | Graduations |
| `FaceText` | Texte libre |
| `FaceInfo` | `1` batterie, `2` date, `3` prochaine alarme, `4` messages non lus |
| `IsWatch`, `IsPhone` | Mode actuel de l'appareil |

Les cotes se comptent sur une grille de 480 points. Le cadran s'ouvre comme une app : ShiClock ne permet pas encore de le choisir comme cadran système.

## Compiler

```powershell
cd "C:\MesApps\MonApp.marep"
marai build
```

| Option | Effet |
|---|---|
| `--arch=arm64` | Pour un appareil Slura |
| `--arch=x64` | Pour le développement et les tests |
| `-O` | Active les optimisations |
| `--out-dir=<dossier>` | Dossier de sortie |
| `--verbose` | Affiche le détail |

## Essayer sur le simulateur

Depuis le dossier de l'app :

```powershell
marai debug connect
marai debug connect <PIN>
marai debug start --log
marai debug stop
```

Le premier `connect` ouvre le simulateur et affiche un code PIN, à donner au second. `start` compile l'app puis l'ouvre, et `--log` affiche le journal.

| Commande `marai debug` | Effet |
|---|---|
| `screenshot capture.png` | Capture l'écran |
| `tap X Y` | Touche un point |
| `swipe X1 Y1 X2 Y2` | Fait glisser |
| `text "..."` | Saisit du texte |
| `key enter` | Appuie sur une touche |
| `stop --keep-simulator` | Ferme seulement l'app |
| `disconnect` | Supprime l'association |

| Touche du simulateur | Position |
|---|---|
| F1 | Fermé |
| F2 | Portable |
| F3 | Tente |
| F4 | Tablette |
| F11 | Téléphone |
| F12 | Montre |

## Convertir des modules React Native ou Expo

Installez d'abord les paquets npm du projet, puis lancez :

```powershell
python generate_mara_from_swift_v3.py "C:\MonProjet\node_modules" "$env:MARATINE_STDLIB" "C:\MesApps" --react-native
```

| Option | App modèle créée |
|---|---|
| `--react-native` | `ShiDialer.marep` |
| `--expo` | `ShiDialerExpo.marep` |
| `--all` ou aucune | Les deux |

> [!CAUTION]
> Une app modèle déjà présente dans le dossier de sortie est **remplacée**.

Chaque paquet converti reçoit un dossier `slura` :

```text
node_modules/<package>/slura/
  Maraset.yaml
  RAbstractallowing.xml
  <package>.marep
  base/<Module>.mara
  base/OEntry_<module>.mara
  bridge/<module>Bridge.js
```

Le fichier `<package>.marep` est une fiche descriptive, pas une app compilée. Le résumé est écrit dans `mara_generation_report.json`, dans le dossier courant. Une réinstallation de `node_modules` efface les dossiers `slura` : gardez-en une copie.

## Publier sur ShiMarket

ShiMarket installe seulement les paquets signés avec la clé privée de Vyft Ltd. Un paquet compilé par vous s'essaie donc sur le simulateur, mais ne s'installe pas depuis un registre. Les apps publiées se trouvent dans [`vyft_ltd_registry`](https://github.com/vylte-finuka/vyft_ltd_registry).

## En cas de problème

| Problème | Solution |
|---|---|
| Le simulateur reste bloqué sur `[S]` | Téléchargez de nouveau le paquet Maratine et réinstallez avec `--force` |
| « ne répond pas » | Choisissez « Attendre » : le simulateur est lent |
| ShiLooker ne s'ouvre plus après `debug start` | Redémarrez le simulateur |
| `MaratineKit base n'existe pas` | Ouvrez un nouveau terminal et vérifiez `$env:MARATINE_STDLIB` |
| `aucun UIViewController ni storyboard trouvé` | Le projet est en SwiftUI ou en Objective-C, ou le dossier est mauvais |
| `existe déjà` | Choisissez un autre nom avec `--name`, ou `--force` pour remplacer |

## Limites

- Les contraintes Auto Layout, couleurs de fond, arrondis et animations ne sont pas reproduits.
- Réseau, caméra, cartes, vues web, dates et minuteries ne sont pas traduits.
- Sans équivalent : `MKMapView`, `WKWebView`, `UIDatePicker`, `UIPickerView`, `UICollectionView`, `UIActivityIndicatorView`, `UIPageControl`, `UIColorWell`, `AVPlayerLayer`, `ARSCNView`.
- Une app UIKit convertie dispose de 50 valeurs d'état.
- `UserDefaults` : seuls les nombres entiers et les booléens sont conservés.
- Les modules React Native et Expo appellent des fonctions que Slura ne fournit pas toutes : elles restent à écrire.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
