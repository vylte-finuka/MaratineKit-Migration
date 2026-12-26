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
> 實驗版本。UIKit 轉換工具只在小型範例專案上試用過，尚未用於真實專案：使用前請先檢查並編譯所產生的程式碼。

## 工具

| 腳本 | 來源 | 結果 |
|---|---|---|
| [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | 使用 Swift 和 UIKit 的 Xcode 專案（`.swift`、`.storyboard`、`.xib`、`.xcassets`；不含 Expo 或 React Native） | 一個 `.marep` 應用程式，每個 `UIViewController` 對應一個畫面 |
| [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | iOS 原生 npm 套件（React Native、Expo） | `.mara` 模組、JavaScript 橋接及應用程式骨架 |

## 安裝

### 1. Maratine 編譯器

需要 64 位元 Windows、[Chocolatey](https://chocolatey.org/install) 及約 5.5 GB 可用空間。將 [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg)（1 GB）下載至 `C:\maratine`，然後**以系統管理員身分**開啟 PowerShell：

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

套件包含編譯器、`marai`、標準程式庫，以及搭載 Slura OS 的 Shixbook To1 模擬器。

安裝時須接受授權合約。完成後開啟新的終端機，以 `maratine-cc --version` 檢查。

### 2. Visual Studio Code 擴充功能

為 `.mara` 檔案提供語法標示、診斷、自動完成及懸停說明。下載 [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix)，然後在其資料夾內執行：

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

## 轉換 UIKit 專案

```powershell
python generate_mara_from_uikit.py "C:\MyProject" "C:\MyApps"
```

| 選項 | 作用 |
|---|---|
| `--name` | 應用程式名稱（預設為 Xcode 專案名稱） |
| `--main` | 首個畫面的類別 |
| `--force` | 取代同名的應用程式 |
| `--strict` | 如有未轉換的程式碼則視為失敗 |
| `--build` | 隨後以 `marai build` 編譯 |

每個 UIKit 控制項都會轉為 ShiUI 套件的控制項：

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
| `UITableView` | Row（僅限常數陣列） |
| `UIAlertController` | Dialog |

動作的程式碼亦會轉換：變數、條件、迴圈、函式、提示及導覽。沒有對應功能的程式碼會保留為 `NON TRADUIT`（未轉換）註解，並連同原因列於 `<App>_rapport.md`。該報告以法文撰寫。

## 在模擬器上試用應用程式

模擬器會隨 Maratine 套件一併安裝。請在應用程式資料夾內執行：

```powershell
cd "C:\MyApps\MyApp.marep"
marai build
marai debug connect
marai debug connect <PIN>
marai debug start
marai debug stop
```

第一個 `connect` 會開啟模擬器並顯示 PIN 碼，請在第二個指令中輸入。模擬器速度較慢：如 Slura 顯示應用程式沒有回應，請選擇等待。

## 轉換 React Native 或 Expo 模組

```powershell
python generate_mara_from_swift_v3.py "C:\MyProject\node_modules" "$env:MARATINE_STDLIB" "C:\MyApps" --react-native
```

腳本會在 `node_modules` 的每個套件內建立 `slura` 資料夾，並建立範例應用程式 `ShiDialer.marep`（`--react-native`）或 `ShiDialerExpo.marep`（`--expo`），**輸出資料夾內現有的同名應用程式會被取代**。

如不加 `--react-native` 或 `--expo`，兩個範例應用程式都會建立。摘要會寫入目前資料夾的 `mara_generation_report.json`。每個 `slura` 資料夾內的 `.marep` 檔案只是說明檔，並非已編譯的應用程式。

## 限制

- 不會重現 Auto Layout 約束：控制項按加入次序由上而下排列。
- SwiftUI 畫面只會列出，不會轉換。
- 網絡、相機、地圖、網頁檢視及計時器均不會轉換。
- 每個轉換後的 UIKit 應用程式可使用 50 個狀態值。
- 所產生的 React Native 模組會呼叫部分 Slura 尚未提供的函式，仍須自行實作。
- `UserDefaults`：只保留整數及布林值。

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
