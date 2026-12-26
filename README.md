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
> Version expérimentale. Le convertisseur UIKit n'a été essayé que sur un petit projet d'exemple, pas sur un vrai projet : relisez le code produit et compilez-le avant de l'utiliser.

## Les outils

| Script | Point de départ | Résultat |
|---|---|---|
| [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | Projet Xcode en Swift et UIKit (`.swift`, `.storyboard`, `.xib`, `.xcassets`), sans Expo ni React Native | Une app `.marep`, avec un écran par `UIViewController` |
| [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | Paquets npm natifs iOS (React Native, Expo) | Modules `.mara`, pont JavaScript et squelettes d'app |

## Installation

### 1. Compilateur Maratine

Il faut Windows 64 bits, [Chocolatey](https://chocolatey.org/install) et environ 5,5 Go libres. Téléchargez [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (1 Go) dans `C:\maratine`, puis ouvrez PowerShell **en administrateur** :

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

Le paquet contient le compilateur, `marai`, la bibliothèque standard et le simulateur du Shixbook To1 avec Slura OS.

L'installation demande d'accepter le contrat de licence. Ouvrez ensuite un nouveau terminal et vérifiez avec `maratine-cc --version`.

### 2. Extension Visual Studio Code

Coloration, diagnostics, complétion et survol des fichiers `.mara`. Téléchargez [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix), puis lancez depuis son dossier :

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

## Convertir un projet UIKit

```powershell
python generate_mara_from_uikit.py "C:\MonProjet" "C:\MesApps"
```

| Option | Effet |
|---|---|
| `--name` | Nom de l'app (par défaut, celui du projet Xcode) |
| `--main` | Classe du premier écran |
| `--force` | Remplace une app du même nom |
| `--strict` | Échoue s'il reste du code non traduit |
| `--build` | Compile ensuite avec `marai build` |

Chaque contrôle UIKit devient un contrôle du kit ShiUI :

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
| `UITableView` | Row (tableaux constants seulement) |
| `UIAlertController` | Dialog |

Le code des actions est aussi traduit : variables, conditions, boucles, fonctions, alertes et navigation. Une ligne sans équivalent reste en commentaire `NON TRADUIT` et figure dans `<App>_rapport.md`, avec sa raison.

## Essayer l'app sur le simulateur

Le simulateur est installé avec le paquet Maratine. Depuis le dossier de l'app :

```powershell
cd "C:\MesApps\MonApp.marep"
marai build
marai debug connect
marai debug connect <PIN>
marai debug start
marai debug stop
```

Le premier `connect` ouvre le simulateur et affiche un code PIN, à donner au second. Le simulateur est lent : si Slura affiche « ne répond pas », choisissez « Attendre ».

## Convertir des modules React Native ou Expo

```powershell
python generate_mara_from_swift_v3.py "C:\MonProjet\node_modules" "$env:MARATINE_STDLIB" "C:\MesApps" --react-native
```

Le script écrit un dossier `slura` dans chaque paquet de `node_modules`. Il crée aussi une app modèle, `ShiDialer.marep` (`--react-native`) ou `ShiDialerExpo.marep` (`--expo`), et **remplace celle qui existe déjà** dans le dossier de sortie.

Sans `--react-native` ni `--expo`, les deux apps modèles sont créées. Le résumé est écrit dans `mara_generation_report.json`, dans le dossier courant. Le fichier `.marep` placé dans chaque dossier `slura` est une fiche descriptive, pas une app compilée.

## Limites

- Les contraintes Auto Layout ne sont pas reproduites : les contrôles sont empilés dans l'ordre d'ajout.
- Les écrans SwiftUI sont signalés, pas convertis.
- Réseau, caméra, cartes, vues web et minuteries ne sont pas traduits.
- Une app UIKit convertie dispose de 50 valeurs d'état.
- Les modules React Native générés appellent des fonctions que Slura ne fournit pas toutes : elles restent à implémenter.
- `UserDefaults` : seuls les nombres entiers et les booléens sont conservés.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
