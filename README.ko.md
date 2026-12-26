<div align="center">

<img src="assets/maratine.png" alt="Maratine" width="180">

# MaratineKit Migration

**Swift 프로젝트를 Slura OS용 Maratine 앱으로 변환**

![Maratine](https://img.shields.io/badge/Maratine-0.1.0--beta-FFCA9B?style=flat-square)
![Slura OS](https://img.shields.io/badge/Slura%20OS-.marep-7699CE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Swift](https://img.shields.io/badge/Swift-UIKit-F05138?style=flat-square&logo=swift&logoColor=white)

[Français](README.md) · [English](README.en.md) · [繁體中文（澳門）](README.zh-MO.md) · [Malagasy](README.mg.md) · **한국어** · [বাংলা](README.bn.md)

</div>

---

> [!WARNING]
> 실험 버전입니다. UIKit 변환기는 작은 예제 프로젝트에서만 시험했으며 실제 프로젝트에서는 아직 시험하지 않았습니다. 생성된 코드를 사용하기 전에 검토하고 컴파일해 보세요.

## 도구

| 스크립트 | 입력 | 결과 |
|---|---|---|
| [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | Swift와 UIKit으로 만든 Xcode 프로젝트 (`.swift`, `.storyboard`, `.xib`, `.xcassets`, Expo와 React Native 제외) | `UIViewController`마다 화면이 하나씩 있는 `.marep` 앱 |
| [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | iOS 네이티브 npm 패키지 (React Native, Expo) | `.mara` 모듈, JavaScript 브리지, 앱 기본 구조 |

## 설치

### 1. Maratine 컴파일러

64비트 Windows, [Chocolatey](https://chocolatey.org/install), 약 5.5GB의 여유 공간이 필요합니다. [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg)(1GB)을 `C:\maratine`에 내려받은 다음 PowerShell을 **관리자 권한으로** 여세요.

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

패키지에는 컴파일러, `marai`, 표준 라이브러리, Slura OS가 실행되는 Shixbook To1 시뮬레이터가 들어 있습니다.

설치 중에 사용권 계약에 동의해야 합니다. 설치 후 새 터미널을 열고 `maratine-cc --version`으로 확인하세요.

### 2. Visual Studio Code 확장

`.mara` 파일의 구문 강조, 진단, 자동 완성, 도움말 표시를 제공합니다. [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix)를 내려받은 다음 해당 폴더에서 실행하세요.

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

## UIKit 프로젝트 변환

```powershell
python generate_mara_from_uikit.py "C:\MyProject" "C:\MyApps"
```

| 옵션 | 기능 |
|---|---|
| `--name` | 앱 이름 (기본값: Xcode 프로젝트 이름) |
| `--main` | 첫 화면의 클래스 |
| `--force` | 같은 이름의 앱을 교체 |
| `--strict` | 변환되지 않은 코드가 있으면 실패로 처리 |
| `--build` | 이어서 `marai build`로 컴파일 |

각 UIKit 컨트롤은 ShiUI 키트의 컨트롤로 바뀝니다.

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
| `UITableView` | Row (상수 배열만) |
| `UIAlertController` | Dialog |

동작 코드도 변환됩니다: 변수, 조건문, 반복문, 함수, 알림, 화면 이동. 대응하는 기능이 없는 줄은 `NON TRADUIT`(변환되지 않음) 주석으로 남고, 이유와 함께 `<App>_rapport.md`에 기록됩니다. 보고서는 프랑스어로 작성됩니다.

## 시뮬레이터에서 앱 실행

시뮬레이터는 Maratine 패키지와 함께 설치됩니다. 앱 폴더에서 실행하세요.

```powershell
cd "C:\MyApps\MyApp.marep"
marai build
marai debug connect
marai debug connect <PIN>
marai debug start
marai debug stop
```

첫 번째 `connect`는 시뮬레이터를 열고 PIN 코드를 표시합니다. 이 코드를 두 번째 명령에 입력하세요. 시뮬레이터는 느립니다. Slura에 앱이 응답하지 않는다고 표시되면 기다리기를 선택하세요.

## React Native 또는 Expo 모듈 변환

```powershell
python generate_mara_from_swift_v3.py "C:\MyProject\node_modules" "$env:MARATINE_STDLIB" "C:\MyApps" --react-native
```

스크립트는 `node_modules`의 각 패키지 안에 `slura` 폴더를 만듭니다. 또한 예제 앱 `ShiDialer.marep`(`--react-native`) 또는 `ShiDialerExpo.marep`(`--expo`)을 만들며, **출력 폴더에 이미 있는 같은 이름의 앱은 교체됩니다**.

`--react-native`와 `--expo`를 모두 생략하면 예제 앱 두 개가 모두 만들어집니다. 요약은 현재 폴더의 `mara_generation_report.json`에 저장됩니다. 각 `slura` 폴더의 `.marep` 파일은 설명 파일이며 컴파일된 앱이 아닙니다.

## 제한 사항

- Auto Layout 제약은 재현되지 않습니다. 컨트롤은 추가된 순서대로 쌓입니다.
- SwiftUI 화면은 보고만 되고 변환되지 않습니다.
- 네트워크, 카메라, 지도, 웹 뷰, 타이머는 변환되지 않습니다.
- 변환된 UIKit 앱은 상태 값을 50개까지 쓸 수 있습니다.
- 생성된 React Native 모듈은 Slura가 아직 제공하지 않는 함수도 호출하므로 직접 구현해야 합니다.
- `UserDefaults`: 정수와 불리언만 저장됩니다.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
