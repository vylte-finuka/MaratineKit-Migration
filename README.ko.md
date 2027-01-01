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
> 실험 버전입니다. UIKit 변환기는 작은 예제 프로젝트에서만 시험했습니다. 생성된 코드를 사용하기 전에 검토하고 컴파일해 보세요.

## 도구 선택

| 프로젝트 | 도구 | 결과 |
|---|---|---|
| Swift와 UIKit으로 만든 Xcode 앱 | [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | `UIViewController`마다 화면이 하나씩 있는 `.marep` 앱 |
| React Native 또는 Expo의 iOS 네이티브 모듈 | [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | `.mara` 모듈, JavaScript 브리지, 예제 앱 |

## 언어별 처리 방식

| 소스 | UIKit 변환기 | React Native / Expo 변환기 |
|---|---|---|
| UIKit을 쓰는 Swift (`.swift`) | 화면, 컨트롤, 동작 코드 | 대상 아님 |
| Expo 모듈의 Swift | 대상 아님 | 함수, 이벤트, 상수 |
| SwiftUI | 보고서에 기록만 하고 변환하지 않음 | 변환하지 않음 |
| Objective-C (`.m`, `.mm`, `.h`) | 경고 없이 무시 | 내보낸 메서드 |
| Interface Builder (`.storyboard`, `.xib`) | 컨트롤, 연결, 화면 이동 | 읽지 않음 |
| 이미지 (`.xcassets`) | PNG 이미지와 앱 아이콘 | 이미지 복사 |
| JavaScript, TypeScript | 읽지 않음 | 변환하지 않고 `.js` 브리지를 생성 |
| 번역 (`NSLocalizedString`) | 변환하지 않음, `.slpl`로 다시 작성 | 변환하지 않음 |

## 설치

### 1. Maratine 컴파일러

64비트 Windows, [Chocolatey](https://chocolatey.org/install), 약 5.5GB의 여유 공간이 필요합니다. [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg)(1GB)을 `C:\maratine`에 내려받은 다음 PowerShell을 **관리자 권한으로** 여세요.

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

설치 중에 사용권 계약에 동의해야 합니다. 패키지에는 컴파일러, `marai`, 표준 라이브러리, Slura OS가 실행되는 Shixbook To1 시뮬레이터가 들어 있습니다. 설치 후 새 터미널을 열고 `maratine-cc --version`으로 확인하세요.

**이미 설치했나요?** 패키지가 수정되었지만 이름과 버전은 그대로입니다. 다시 내려받은 다음 강제로 재설치하세요.

```powershell
choco install maratine --pre --force --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

### 2. Visual Studio Code 확장

`.mara` 파일의 구문 강조, 진단, 자동 완성, 도움말 표시를 제공합니다. [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix)를 내려받은 다음 해당 폴더에서 실행하세요.

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

### 3. 변환 도구

Python 3.9 이상이 필요하며 다른 패키지는 필요 없습니다.

```powershell
git clone https://github.com/vylte-finuka/MaratineKit-Migration
cd MaratineKit-Migration
```

## UIKit 프로젝트 변환

Xcode 프로젝트 폴더와 앱을 만들 폴더를 차례로 지정하세요.

```powershell
python generate_mara_from_uikit.py "C:\MyProject" "C:\MyApps"
```

| 옵션 | 기능 |
|---|---|
| `--name` | 앱 이름 (기본값: Xcode 프로젝트 이름) |
| `--main` | 첫 화면의 클래스 |
| `--force` | 같은 이름의 앱을 직접 수정한 내용까지 **교체** |
| `--strict` | 변환되지 않은 코드가 있으면 실패로 처리 |
| `--build` | 이어서 `marai build`로 컴파일 |

`Pods`, `Carthage`, `build`, `DerivedData`, `.build`, `.git`, `node_modules` 폴더는 무시됩니다.

### 생성되는 파일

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

| 파일 | 역할 |
|---|---|
| `Maraset.yaml` | 앱 이름, 버전, 아이콘, 권한 |
| `RAbstractallowing.xml` | 권한 부여 규칙 |
| `OEntry.mara`, `LAPrevent.mara` | 진입점과 생명 주기 |
| `TemplateView.mara` | 창과 화면 전환 |
| `Ecran<Xxx>.mara` | 화면마다 파일 하나 |
| `UIKitTexte.mara` | 바꿀 수 있는 텍스트 |

### 컨트롤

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

`UITableView`는 상수 배열만 변환됩니다.

### Swift 코드와 Maratine 코드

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

이 표는 단순화한 것입니다. 앱에서는 화면의 변수가 창 상태(`WinState`)에 저장됩니다. 소수는 1000분의 1 단위로 저장되고, 바꿀 수 있는 텍스트는 각각 256바이트까지입니다. 알림, 화면 이동, 클립보드도 변환됩니다.

### 직접 마무리하기

대응하는 기능이 없는 줄은 Swift 줄 번호와 함께 `NON TRADUIT`(변환되지 않음) 주석으로 남습니다. 이유와 함께 `<App>_rapport.md`에도 기록됩니다. 보고서는 프랑스어로 작성됩니다.

1. 보고서를 열고 각 줄을 처리하세요.
2. `base`에서 `NON TRADUIT`를 찾아 해당하는 Maratine 코드를 작성하세요.
3. 배치와 색상을 다시 조정하세요. 컨트롤은 추가된 순서대로 쌓입니다.
4. 그 뒤에는 `--force`로 도구를 다시 실행하지 마세요. 수정한 내용이 사라집니다.

## 앱 번역

`NSLocalizedString`과 `Localizable.strings`의 텍스트는 옮겨지지 않습니다. 앱 안에 `langs` 폴더를 만들고 언어마다 파일을 하나씩 두세요. 예: `langs/fr-FR.slpl`

```text
name: fr-FR
keyboard: AZERTY (France)

msgid "New game"
msgstr "Nouvelle partie"
```

그런 다음 `Tr`로 텍스트를 표시하세요.

```text
<MaratineKit***SluLang***Core***Tr>("New game")
```

Vyft 레지스트리의 앱은 `en-US`, `fr-FR`, `ko-KR`, `zh-CN`, `zh-MO`, `zh-TW`를 사용합니다. Slura OS는 `bn-BD`, `mg-MG`, `nb-NO`, `pt-BR`도 제공합니다.

## 시계 화면 만들기

UIKit 시계 화면은 회전과 타이머를 사용하는데, 변환기는 이를 변환하지 않습니다. 배경 이미지는 그대로 두고 바늘을 ShiUIWear로 그리세요.

```text
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceInfo>(x, y, side, 300, 2, 0xFF7A3B46, fnt);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceHourDeg>(), (0 - 22), 134, 11, 0xFFB5655C);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceMinuteDeg>(), (0 - 26), 198, 8, 0xFFC27468);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceSecondDeg>(), (0 - 40), 224, 2, 0xFF8C3F4A);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceCap>(x, y, side, 16, 0xFFB5655C);
```

| 함수 | 용도 |
|---|---|
| `FaceHand` | 바늘: 각도, 시작점, 길이, 두께, 색상 |
| `FaceCap` | 중심축 |
| `FaceTicks` | 눈금 |
| `FaceText` | 자유 텍스트 |
| `FaceInfo` | `1` 배터리, `2` 날짜, `3` 다음 알람, `4` 읽지 않은 메시지 |
| `IsWatch`, `IsPhone` | 기기의 현재 모드 |

크기는 480포인트 격자를 기준으로 합니다. 시계 화면은 앱으로 열립니다. 아직 ShiClock에서 시스템 시계 화면으로 선택할 수 없습니다.

## 컴파일

```powershell
cd "C:\MyApps\MyApp.marep"
marai build
```

| 옵션 | 기능 |
|---|---|
| `--arch=arm64` | Slura 기기용 |
| `--arch=x64` | 개발 및 테스트용 |
| `-O` | 최적화 사용 |
| `--out-dir=<폴더>` | 출력 폴더 |
| `--verbose` | 자세한 내용 표시 |

## 시뮬레이터에서 실행

앱 폴더에서 실행하세요.

```powershell
marai debug connect
marai debug connect <PIN>
marai debug start --log
marai debug stop
```

첫 번째 `connect`는 시뮬레이터를 열고 PIN 코드를 표시합니다. 이 코드를 두 번째 명령에 입력하세요. `start`는 앱을 컴파일한 뒤 열고, `--log`는 로그를 표시합니다.

| `marai debug` 명령 | 기능 |
|---|---|
| `screenshot capture.png` | 화면 캡처 |
| `tap X Y` | 한 지점 누르기 |
| `swipe X1 Y1 X2 Y2` | 밀기 |
| `text "..."` | 텍스트 입력 |
| `key enter` | 키 누르기 |
| `stop --keep-simulator` | 앱만 닫기 |
| `disconnect` | 연결 정보 삭제 |

| 시뮬레이터 키 | 형태 |
|---|---|
| F1 | 닫힘 |
| F2 | 노트북 |
| F3 | 텐트 |
| F4 | 태블릿 |
| F11 | 휴대전화 |
| F12 | 시계 |

## React Native 또는 Expo 모듈 변환

먼저 프로젝트의 npm 패키지를 설치한 다음 실행하세요.

```powershell
python generate_mara_from_swift_v3.py "C:\MyProject\node_modules" "$env:MARATINE_STDLIB" "C:\MyApps" --react-native
```

| 옵션 | 생성되는 예제 앱 |
|---|---|
| `--react-native` | `ShiDialer.marep` |
| `--expo` | `ShiDialerExpo.marep` |
| `--all` 또는 옵션 없음 | 둘 다 |

> [!CAUTION]
> 출력 폴더에 이미 있는 예제 앱은 **교체됩니다**.

변환된 패키지마다 `slura` 폴더가 생깁니다.

```text
node_modules/<package>/slura/
  Maraset.yaml
  RAbstractallowing.xml
  <package>.marep
  base/<Module>.mara
  base/OEntry_<module>.mara
  bridge/<module>Bridge.js
```

`<package>.marep` 파일은 설명 파일이며 컴파일된 앱이 아닙니다. 요약은 현재 폴더의 `mara_generation_report.json`에 저장됩니다. `node_modules`를 다시 설치하면 `slura` 폴더가 삭제되므로 사본을 보관하세요.

## ShiMarket에 게시

ShiMarket은 Vyft Ltd의 개인 키로 서명된 패키지만 설치합니다. 따라서 직접 컴파일한 패키지는 시뮬레이터에서 시험할 수 있지만 레지스트리에서 설치할 수는 없습니다. 게시된 앱은 [`vyft_ltd_registry`](https://github.com/vylte-finuka/vyft_ltd_registry)에 있습니다.

## 문제 해결

| 문제 | 해결 방법 |
|---|---|
| 시뮬레이터가 `[S]`에서 멈춤 | Maratine 패키지를 다시 내려받고 `--force`로 재설치 |
| Slura에 앱이 응답하지 않는다고 표시됨 | 기다리기를 선택하세요. 시뮬레이터는 느립니다 |
| `debug start` 후 ShiLooker가 열리지 않음 | 시뮬레이터 다시 시작 |
| `MaratineKit base n'existe pas` (라이브러리 폴더 없음) | 새 터미널을 열고 `$env:MARATINE_STDLIB` 확인 |
| `aucun UIViewController ni storyboard trouvé` (화면 없음) | SwiftUI 또는 Objective-C 프로젝트이거나 폴더가 잘못됨 |
| `existe déjà` (이미 있음) | `--name`으로 다른 이름을 쓰거나 `--force`로 교체 |

## 제한 사항

- Auto Layout 제약, 배경색, 둥근 모서리, 애니메이션은 재현되지 않습니다.
- 네트워크, 카메라, 지도, 웹 뷰, 날짜, 타이머는 변환되지 않습니다.
- 대응 항목 없음: `MKMapView`, `WKWebView`, `UIDatePicker`, `UIPickerView`, `UICollectionView`, `UIActivityIndicatorView`, `UIPageControl`, `UIColorWell`, `AVPlayerLayer`, `ARSCNView`.
- 변환된 UIKit 앱은 상태 값을 50개까지 쓸 수 있습니다.
- `UserDefaults`: 정수와 불리언만 저장됩니다.
- React Native와 Expo 모듈은 Slura가 아직 제공하지 않는 함수도 호출하므로 직접 작성해야 합니다.

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
