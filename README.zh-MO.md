<div align="center">

<img src="assets/maratine.png" alt="Maratine" width="180">

# MaratineKit Migration

**將 Swift 專案轉換為 Slura OS 的 Maratine 應用程式**

![Maratine](https://img.shields.io/badge/Maratine-0.1.0--beta-FFCA9B?style=flat-square)
![Slura OS](https://img.shields.io/badge/Slura%20OS-.marep-7699CE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Swift](https://img.shields.io/badge/Swift-UIKit-F05138?style=flat-square&logo=swift&logoColor=white)

[Français](README.md) · [English](README.en.md) · **繁體中文（澳門）** · [Malagasy](README.mg.md) · [한국어](README.ko.md) · [বাংলা](README.bn.md)

</div>

---

> [!WARNING]
> 實驗版本。UIKit 轉換工具只在小型範例專案上試用過：使用前請先檢查並編譯所產生的程式碼。

## 選擇工具

| 你的專案 | 工具 | 結果 |
|---|---|---|
| 使用 Swift 和 UIKit 的 Xcode 應用程式 | [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | 一個 `.marep` 應用程式，每個 `UIViewController` 對應一個畫面 |
| React Native 或 Expo 的 iOS 原生模組 | [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | `.mara` 模組、JavaScript 橋接及範例應用程式 |

## 各種語言的處理方式

| 來源 | UIKit 轉換工具 | React Native／Expo 轉換工具 |
|---|---|---|
| Swift 與 UIKit（`.swift`） | 畫面、控制項及動作程式碼 | 不適用 |
| Expo 模組的 Swift | 不適用 | 函式、事件、常數 |
| SwiftUI | 列於報告，不會轉換 | 不會轉換 |
| Objective-C（`.m`、`.mm`、`.h`） | 略過，且不會提示 | 匯出的方法 |
| Interface Builder（`.storyboard`、`.xib`） | 控制項、連結及導覽 | 不讀取 |
| 圖片（`.xcassets`） | PNG 圖片及應用程式圖示 | 複製圖片 |
| JavaScript、TypeScript | 不讀取 | 不會轉換，只會建立 `.js` 橋接檔 |
| 翻譯（`NSLocalizedString`） | 不會轉換，須以 `.slpl` 重新建立 | 不會轉換 |

## 安裝

### 1. Maratine 編譯器

需要 64 位元 Windows、[Chocolatey](https://chocolatey.org/install) 及約 5.5 GB 可用空間。將 [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg)（1 GB）下載至 `C:\maratine`，然後**以系統管理員身分**開啟 PowerShell：

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

安裝時須接受授權合約。套件包含編譯器、`marai`、標準程式庫，以及搭載 Slura OS 的 Shixbook To1 模擬器。完成後開啟新的終端機，以 `maratine-cc --version` 檢查。

**已經安裝？** 套件已修正，但名稱和版本沒有改變。請重新下載，然後強制重新安裝：

```powershell
choco install maratine --pre --force --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

### 2. Visual Studio Code 擴充功能

為 `.mara` 檔案提供語法標示、診斷、自動完成及懸停說明。下載 [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix)，然後在其資料夾內執行：

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

### 3. 轉換工具

需要 Python 3.9 或更新版本，無須安裝其他套件：

```powershell
git clone https://github.com/vylte-finuka/MaratineKit-Migration
cd MaratineKit-Migration
```

## 轉換 UIKit 專案

先輸入 Xcode 專案資料夾，再輸入用來建立應用程式的資料夾：

```powershell
python generate_mara_from_uikit.py "C:\MyProject" "C:\MyApps"
```

| 選項 | 作用 |
|---|---|
| `--name` | 應用程式名稱（預設為 Xcode 專案名稱） |
| `--main` | 首個畫面的類別 |
| `--force` | **取代**同名的應用程式，包括你所作的修改 |
| `--strict` | 如有未轉換的程式碼則視為失敗 |
| `--build` | 隨後以 `marai build` 編譯 |

`Pods`、`Carthage`、`build`、`DerivedData`、`.build`、`.git` 及 `node_modules` 資料夾會被略過。

### 所建立的檔案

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

| 檔案 | 用途 |
|---|---|
| `Maraset.yaml` | 應用程式的名稱、版本、圖示及權限 |
| `RAbstractallowing.xml` | 授權規則 |
| `OEntry.mara`、`LAPrevent.mara` | 進入點及生命週期 |
| `TemplateView.mara` | 視窗及畫面切換 |
| `Ecran<Xxx>.mara` | 每個畫面一個檔案 |
| `UIKitTexte.mara` | 可修改的文字 |

### 控制項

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

`UITableView` 只支援常數陣列。

### Swift 與 Maratine 程式碼對照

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

此表已簡化：在應用程式中，畫面的變數會存放於視窗狀態（`WinState`）。小數以千分之一為單位儲存，每段可修改的文字上限為 256 位元組。提示、導覽及剪貼簿亦會轉換。

### 手動完成

沒有對應功能的程式碼會保留為 `NON TRADUIT`（未轉換）註解，並標明 Swift 行號。該行亦會連同原因列於 `<App>_rapport.md`。報告以法文撰寫。

1. 開啟報告，逐行處理。
2. 在 `base` 內搜尋 `NON TRADUIT`，寫上相應的 Maratine 程式碼。
3. 重新調整版面及顏色：控制項按加入次序排列。
4. 之後不要再以 `--force` 執行工具，否則你的修改會遺失。

## 翻譯應用程式

`NSLocalizedString` 及 `Localizable.strings` 的文字不會保留。請在應用程式內建立 `langs` 資料夾，每種語言一個檔案，例如 `langs/fr-FR.slpl`：

```text
name: fr-FR
keyboard: AZERTY (France)

msgid "New game"
msgstr "Nouvelle partie"
```

然後以 `Tr` 顯示文字：

```text
<MaratineKit***SluLang***Core***Tr>("New game")
```

Vyft 登錄庫的應用程式使用 `en-US`、`fr-FR`、`ko-KR`、`zh-CN`、`zh-MO` 及 `zh-TW`。Slura OS 另提供 `bn-BD`、`mg-MG`、`nb-NO` 及 `pt-BR`。

## 製作手錶錶面

UIKit 錶面依靠旋轉及計時器，轉換工具不支援這些功能。請保留背景圖片，並以 ShiUIWear 繪製指針：

```text
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceInfo>(x, y, side, 300, 2, 0xFF7A3B46, fnt);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceHourDeg>(), (0 - 22), 134, 11, 0xFFB5655C);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceMinuteDeg>(), (0 - 26), 198, 8, 0xFFC27468);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceSecondDeg>(), (0 - 40), 224, 2, 0xFF8C3F4A);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceCap>(x, y, side, 16, 0xFFB5655C);
```

| 函式 | 用途 |
|---|---|
| `FaceHand` | 指針：角度、起點、長度、粗細、顏色 |
| `FaceCap` | 中心軸 |
| `FaceTicks` | 刻度 |
| `FaceText` | 自訂文字 |
| `FaceInfo` | `1` 電量、`2` 日期、`3` 下一個鬧鐘、`4` 未讀訊息 |
| `IsWatch`、`IsPhone` | 裝置目前的模式 |

尺寸以 480 點的網格計算。錶面會以應用程式形式開啟：ShiClock 暫時未能將其選為系統錶面。

## 編譯

```powershell
cd "C:\MyApps\MyApp.marep"
marai build
```

| 選項 | 作用 |
|---|---|
| `--arch=arm64` | 用於 Slura 裝置 |
| `--arch=x64` | 用於開發及測試 |
| `-O` | 啟用最佳化 |
| `--out-dir=<資料夾>` | 輸出資料夾 |
| `--verbose` | 顯示詳細資料 |

## 在模擬器上試用

在應用程式資料夾內執行：

```powershell
marai debug connect
marai debug connect <PIN>
marai debug start --log
marai debug stop
```

第一個 `connect` 會開啟模擬器並顯示 PIN 碼，請在第二個指令中輸入。`start` 會編譯並開啟應用程式，`--log` 會顯示記錄。

| `marai debug` 指令 | 作用 |
|---|---|
| `screenshot capture.png` | 擷取畫面 |
| `tap X Y` | 輕觸某一點 |
| `swipe X1 Y1 X2 Y2` | 滑動 |
| `text "..."` | 輸入文字 |
| `key enter` | 按下按鍵 |
| `stop --keep-simulator` | 只關閉應用程式 |
| `disconnect` | 移除配對 |

| 模擬器按鍵 | 形態 |
|---|---|
| F1 | 合上 |
| F2 | 手提電腦 |
| F3 | 帳篷 |
| F4 | 平板電腦 |
| F11 | 手機 |
| F12 | 手錶 |

## 轉換 React Native 或 Expo 模組

請先安裝專案的 npm 套件，然後執行：

```powershell
python generate_mara_from_swift_v3.py "C:\MyProject\node_modules" "$env:MARATINE_STDLIB" "C:\MyApps" --react-native
```

| 選項 | 所建立的範例應用程式 |
|---|---|
| `--react-native` | `ShiDialer.marep` |
| `--expo` | `ShiDialerExpo.marep` |
| `--all` 或不加選項 | 兩個都建立 |

> [!CAUTION]
> 輸出資料夾內現有的範例應用程式會**被取代**。

每個已轉換的套件都會有一個 `slura` 資料夾：

```text
node_modules/<package>/slura/
  Maraset.yaml
  RAbstractallowing.xml
  <package>.marep
  base/<Module>.mara
  base/OEntry_<module>.mara
  bridge/<module>Bridge.js
```

`<package>.marep` 只是說明檔，並非已編譯的應用程式。摘要會寫入目前資料夾的 `mara_generation_report.json`。重新安裝 `node_modules` 會刪除 `slura` 資料夾，請保留副本。

## 在 ShiMarket 發佈

ShiMarket 只安裝以 Vyft Ltd 私密金鑰簽署的套件。因此，你自行編譯的套件可在模擬器上試用，但不能從登錄庫安裝。已發佈的應用程式位於 [`vyft_ltd_registry`](https://github.com/vylte-finuka/vyft_ltd_registry)。

## 疑難排解

| 問題 | 解決方法 |
|---|---|
| 模擬器停在 `[S]` | 重新下載 Maratine 套件，並以 `--force` 重新安裝 |
| Slura 顯示應用程式沒有回應 | 選擇等待：模擬器速度較慢 |
| 執行 `debug start` 後無法開啟 ShiLooker | 重新啟動模擬器 |
| `MaratineKit base n'existe pas`（找不到程式庫資料夾） | 開啟新的終端機，並檢查 `$env:MARATINE_STDLIB` |
| `aucun UIViewController ni storyboard trouvé`（找不到畫面） | 專案使用 SwiftUI 或 Objective-C，或資料夾不正確 |
| `existe déjà`（已存在） | 以 `--name` 另選名稱，或以 `--force` 取代 |

## 限制

- 不會重現 Auto Layout 約束、背景顏色、圓角及動畫。
- 網絡、相機、地圖、網頁檢視、日期及計時器均不會轉換。
- 沒有對應項目：`MKMapView`、`WKWebView`、`UIDatePicker`、`UIPickerView`、`UICollectionView`、`UIActivityIndicatorView`、`UIPageControl`、`UIColorWell`、`AVPlayerLayer`、`ARSCNView`。
- 每個轉換後的 UIKit 應用程式可使用 50 個狀態值。
- `UserDefaults`：只保留整數及布林值。
- React Native 及 Expo 模組會呼叫部分 Slura 尚未提供的函式，仍須自行編寫。

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
