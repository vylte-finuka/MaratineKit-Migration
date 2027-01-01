<div align="center">

<img src="assets/maratine.png" alt="Maratine" width="180">

# MaratineKit Migration

**Swift প্রকল্পকে Slura OS-এর Maratine অ্যাপে রূপান্তর করুন**

![Maratine](https://img.shields.io/badge/Maratine-0.1.0--beta-FFCA9B?style=flat-square)
![Slura OS](https://img.shields.io/badge/Slura%20OS-.marep-7699CE?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Swift](https://img.shields.io/badge/Swift-UIKit-F05138?style=flat-square&logo=swift&logoColor=white)

[Français](README.md) · [English](README.en.md) · [繁體中文（澳門）](README.zh-MO.md) · [Malagasy](README.mg.md) · [한국어](README.ko.md) · **বাংলা**

</div>

---

> [!WARNING]
> এটি পরীক্ষামূলক সংস্করণ। UIKit রূপান্তরকারী শুধু ছোট নমুনা প্রকল্পে পরীক্ষা করা হয়েছে: ব্যবহারের আগে তৈরি হওয়া কোড দেখে নিন এবং কম্পাইল করুন।

## কোন টুল ব্যবহার করবেন

| আপনার প্রকল্প | টুল | ফলাফল |
|---|---|---|
| Swift ও UIKit-এ তৈরি Xcode অ্যাপ | [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | একটি `.marep` অ্যাপ, প্রতিটি `UIViewController`-এর জন্য একটি স্ক্রিন |
| React Native বা Expo-র নেটিভ iOS মডিউল | [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | `.mara` মডিউল, JavaScript ব্রিজ ও নমুনা অ্যাপ |

## কোন ভাষা থেকে কী পড়া হয়

| উৎস | UIKit রূপান্তরকারী | React Native / Expo রূপান্তরকারী |
|---|---|---|
| UIKit-সহ Swift (`.swift`) | স্ক্রিন, কন্ট্রোল ও অ্যাকশনের কোড | এর জন্য নয় |
| Expo মডিউলের Swift | এর জন্য নয় | ফাংশন, ইভেন্ট, ধ্রুবক |
| SwiftUI | রিপোর্টে উল্লেখ করা হয়, রূপান্তর হয় না | রূপান্তর হয় না |
| Objective-C (`.m`, `.mm`, `.h`) | কোনো সতর্কতা ছাড়াই বাদ দেওয়া হয় | এক্সপোর্ট করা মেথড |
| Interface Builder (`.storyboard`, `.xib`) | কন্ট্রোল, সংযোগ ও নেভিগেশন | পড়া হয় না |
| ছবি (`.xcassets`) | PNG ছবি ও অ্যাপের আইকন | ছবি কপি করা হয় |
| JavaScript, TypeScript | পড়া হয় না | রূপান্তর হয় না: একটি `.js` ব্রিজ তৈরি হয় |
| অনুবাদ (`NSLocalizedString`) | রূপান্তর হয় না, `.slpl`-এ আবার লিখতে হবে | রূপান্তর হয় না |

## ইনস্টলেশন

### ১. Maratine কম্পাইলার

৬৪-বিট Windows, [Chocolatey](https://chocolatey.org/install) এবং প্রায় ৫.৫ GB খালি জায়গা লাগবে। [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (১ GB) `C:\maratine` ফোল্ডারে ডাউনলোড করুন, তারপর PowerShell **অ্যাডমিনিস্ট্রেটর হিসেবে** খুলুন:

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

ইনস্টল করার সময় লাইসেন্স চুক্তি মেনে নিতে হবে। প্যাকেজে কম্পাইলার, `marai`, স্ট্যান্ডার্ড লাইব্রেরি এবং Slura OS-সহ Shixbook To1 সিমুলেটর আছে। এরপর নতুন টার্মিনাল খুলে `maratine-cc --version` দিয়ে যাচাই করুন।

**আগে থেকেই ইনস্টল করা আছে?** প্যাকেজটি সংশোধন করা হয়েছে, কিন্তু নাম ও সংস্করণ একই আছে। আবার ডাউনলোড করে জোর করে পুনরায় ইনস্টল করুন:

```powershell
choco install maratine --pre --force --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

### ২. Visual Studio Code এক্সটেনশন

এটি `.mara` ফাইলে সিনট্যাক্স হাইলাইট, ত্রুটি নির্ণয়, স্বয়ংক্রিয় পূরণ ও হোভার সহায়তা দেয়। [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix) ডাউনলোড করে তার ফোল্ডার থেকে চালান:

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

### ৩. রূপান্তরের টুল

Python 3.9 বা নতুন সংস্করণ লাগবে, অন্য কিছু লাগবে না:

```powershell
git clone https://github.com/vylte-finuka/MaratineKit-Migration
cd MaratineKit-Migration
```

## UIKit প্রকল্প রূপান্তর

প্রথমে Xcode প্রকল্পের ফোল্ডার, তারপর যে ফোল্ডারে অ্যাপ তৈরি হবে সেটি দিন:

```powershell
python generate_mara_from_uikit.py "C:\MyProject" "C:\MyApps"
```

| অপশন | কাজ |
|---|---|
| `--name` | অ্যাপের নাম (ডিফল্ট: Xcode প্রকল্পের নাম) |
| `--main` | প্রথম স্ক্রিনের ক্লাস |
| `--force` | একই নামের অ্যাপ **প্রতিস্থাপন করে**, আপনার পরিবর্তনসহ |
| `--strict` | অরূপান্তরিত কোড থাকলে ব্যর্থ হয় |
| `--build` | এরপর `marai build` দিয়ে কম্পাইল করে |

`Pods`, `Carthage`, `build`, `DerivedData`, `.build`, `.git` ও `node_modules` ফোল্ডার বাদ দেওয়া হয়।

### যেসব ফাইল তৈরি হয়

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

| ফাইল | ভূমিকা |
|---|---|
| `Maraset.yaml` | অ্যাপের নাম, সংস্করণ, আইকন ও অনুমতি |
| `RAbstractallowing.xml` | অনুমোদনের নিয়ম |
| `OEntry.mara`, `LAPrevent.mara` | প্রবেশবিন্দু ও জীবনচক্র |
| `TemplateView.mara` | উইন্ডো ও স্ক্রিন বদল |
| `Ecran<Xxx>.mara` | প্রতিটি স্ক্রিনের জন্য একটি ফাইল |
| `UIKitTexte.mara` | পরিবর্তনযোগ্য লেখা |

### কন্ট্রোল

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

`UITableView` শুধু ধ্রুবক অ্যারের ক্ষেত্রে রূপান্তর হয়।

### Swift কোড ও Maratine কোড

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

এই সারণি সরল করা হয়েছে: অ্যাপে স্ক্রিনের ভেরিয়েবল উইন্ডোর অবস্থায় (`WinState`) রাখা হয়। দশমিক সংখ্যা হাজার ভাগের এক ভাগ এককে রাখা হয়, আর প্রতিটি পরিবর্তনযোগ্য লেখার সীমা ২৫৬ বাইট। সতর্কবার্তা, নেভিগেশন ও ক্লিপবোর্ডও রূপান্তর হয়।

### হাতে শেষ করা

যে লাইনের সমতুল্য নেই, সেটি Swift লাইন নম্বরসহ `NON TRADUIT` (অরূপান্তরিত) মন্তব্য হিসেবে থেকে যায়। কারণসহ সেটি `<App>_rapport.md`-তেও থাকে। রিপোর্টটি ফরাসি ভাষায় লেখা।

1. রিপোর্ট খুলে প্রতিটি লাইন দেখুন।
2. `base`-এ `NON TRADUIT` খুঁজে সংশ্লিষ্ট Maratine কোড লিখুন।
3. বিন্যাস ও রং আবার ঠিক করুন: কন্ট্রোলগুলো যোগ করার ক্রমে সাজানো থাকে।
4. এরপর `--force` দিয়ে টুলটি আর চালাবেন না: আপনার পরিবর্তন হারিয়ে যাবে।

## অ্যাপ অনুবাদ করা

`NSLocalizedString` ও `Localizable.strings`-এর লেখা নেওয়া হয় না। অ্যাপের মধ্যে `langs` ফোল্ডার তৈরি করুন, প্রতিটি ভাষার জন্য একটি ফাইল, যেমন `langs/fr-FR.slpl`:

```text
name: fr-FR
keyboard: AZERTY (France)

msgid "New game"
msgstr "Nouvelle partie"
```

তারপর `Tr` দিয়ে লেখাটি দেখান:

```text
<MaratineKit***SluLang***Core***Tr>("New game")
```

Vyft রেজিস্ট্রির অ্যাপগুলো `en-US`, `fr-FR`, `ko-KR`, `zh-CN`, `zh-MO` ও `zh-TW` ব্যবহার করে। Slura OS-এ `bn-BD`, `mg-MG`, `nb-NO` ও `pt-BR`-ও আছে।

## ঘড়ির ডায়াল তৈরি

UIKit ডায়াল ঘূর্ণন ও টাইমারের ওপর নির্ভর করে, যা রূপান্তরকারী অনুবাদ করে না। পটভূমির ছবি রেখে ShiUIWear দিয়ে কাঁটা আঁকুন:

```text
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceInfo>(x, y, side, 300, 2, 0xFF7A3B46, fnt);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceHourDeg>(), (0 - 22), 134, 11, 0xFFB5655C);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceMinuteDeg>(), (0 - 26), 198, 8, 0xFFC27468);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceHand>(x, y, side, <MaratineKit***ShiUI***Wear***FaceSecondDeg>(), (0 - 40), 224, 2, 0xFF8C3F4A);
let _: <i32> = <MaratineKit***ShiUI***Wear***FaceCap>(x, y, side, 16, 0xFFB5655C);
```

| ফাংশন | ব্যবহার |
|---|---|
| `FaceHand` | কাঁটা: কোণ, শুরু, দৈর্ঘ্য, পুরুত্ব, রং |
| `FaceCap` | কেন্দ্রের অক্ষ |
| `FaceTicks` | দাগ |
| `FaceText` | নিজের লেখা |
| `FaceInfo` | `1` ব্যাটারি, `2` তারিখ, `3` পরবর্তী অ্যালার্ম, `4` অপঠিত বার্তা |
| `IsWatch`, `IsPhone` | ডিভাইসের বর্তমান মোড |

মাপ ৪৮০ পয়েন্টের গ্রিডে ধরা হয়। ডায়ালটি অ্যাপ হিসেবে খোলে: ShiClock-এ এখনও এটিকে সিস্টেম ডায়াল হিসেবে বেছে নেওয়া যায় না।

## কম্পাইল

```powershell
cd "C:\MyApps\MyApp.marep"
marai build
```

| অপশন | কাজ |
|---|---|
| `--arch=arm64` | Slura ডিভাইসের জন্য |
| `--arch=x64` | ডেভেলপমেন্ট ও পরীক্ষার জন্য |
| `-O` | অপ্টিমাইজেশন চালু করে |
| `--out-dir=<ফোল্ডার>` | আউটপুট ফোল্ডার |
| `--verbose` | বিস্তারিত দেখায় |

## সিমুলেটরে চালানো

অ্যাপের ফোল্ডার থেকে:

```powershell
marai debug connect
marai debug connect <PIN>
marai debug start --log
marai debug stop
```

প্রথম `connect` সিমুলেটর খোলে এবং একটি PIN কোড দেখায়, সেটি দ্বিতীয় কমান্ডে দিন। `start` অ্যাপ কম্পাইল করে খোলে, আর `--log` লগ দেখায়।

| `marai debug` কমান্ড | কাজ |
|---|---|
| `screenshot capture.png` | স্ক্রিনের ছবি তোলে |
| `tap X Y` | একটি বিন্দুতে স্পর্শ করে |
| `swipe X1 Y1 X2 Y2` | সোয়াইপ করে |
| `text "..."` | লেখা টাইপ করে |
| `key enter` | একটি কী চাপে |
| `stop --keep-simulator` | শুধু অ্যাপ বন্ধ করে |
| `disconnect` | সংযোগের তথ্য মুছে দেয় |

| সিমুলেটরের কী | অবস্থান |
|---|---|
| F1 | বন্ধ |
| F2 | ল্যাপটপ |
| F3 | তাঁবু |
| F4 | ট্যাবলেট |
| F11 | ফোন |
| F12 | ঘড়ি |

## React Native বা Expo মডিউল রূপান্তর

আগে প্রকল্পের npm প্যাকেজ ইনস্টল করুন, তারপর চালান:

```powershell
python generate_mara_from_swift_v3.py "C:\MyProject\node_modules" "$env:MARATINE_STDLIB" "C:\MyApps" --react-native
```

| অপশন | যে নমুনা অ্যাপ তৈরি হয় |
|---|---|
| `--react-native` | `ShiDialer.marep` |
| `--expo` | `ShiDialerExpo.marep` |
| `--all` বা কোনোটিই না | দুটিই |

> [!CAUTION]
> আউটপুট ফোল্ডারে আগে থেকে থাকা নমুনা অ্যাপ **প্রতিস্থাপিত হয়**।

প্রতিটি রূপান্তরিত প্যাকেজে একটি `slura` ফোল্ডার তৈরি হয়:

```text
node_modules/<package>/slura/
  Maraset.yaml
  RAbstractallowing.xml
  <package>.marep
  base/<Module>.mara
  base/OEntry_<module>.mara
  bridge/<module>Bridge.js
```

`<package>.marep` একটি বিবরণ ফাইল, কম্পাইল করা অ্যাপ নয়। সারাংশ বর্তমান ফোল্ডারের `mara_generation_report.json`-এ লেখা হয়। `node_modules` আবার ইনস্টল করলে `slura` ফোল্ডারগুলো মুছে যায়: একটি কপি রাখুন।

## ShiMarket-এ প্রকাশ

ShiMarket শুধু Vyft Ltd-এর প্রাইভেট কী দিয়ে স্বাক্ষরিত প্যাকেজ ইনস্টল করে। তাই আপনার কম্পাইল করা প্যাকেজ সিমুলেটরে চালানো যায়, কিন্তু রেজিস্ট্রি থেকে ইনস্টল করা যায় না। প্রকাশিত অ্যাপগুলো [`vyft_ltd_registry`](https://github.com/vylte-finuka/vyft_ltd_registry)-তে আছে।

## সমস্যা সমাধান

| সমস্যা | সমাধান |
|---|---|
| সিমুলেটর `[S]`-এ আটকে থাকে | Maratine প্যাকেজ আবার ডাউনলোড করে `--force` দিয়ে ইনস্টল করুন |
| Slura জানায় অ্যাপ সাড়া দিচ্ছে না | অপেক্ষা বেছে নিন: সিমুলেটর ধীরগতির |
| `debug start`-এর পর ShiLooker খোলে না | সিমুলেটর আবার চালু করুন |
| `MaratineKit base n'existe pas` (লাইব্রেরির ফোল্ডার পাওয়া যায়নি) | নতুন টার্মিনাল খুলে `$env:MARATINE_STDLIB` যাচাই করুন |
| `aucun UIViewController ni storyboard trouvé` (কোনো স্ক্রিন পাওয়া যায়নি) | প্রকল্পটি SwiftUI বা Objective-C-তে লেখা, অথবা ফোল্ডার ভুল |
| `existe déjà` (আগে থেকেই আছে) | `--name` দিয়ে অন্য নাম দিন, বা `--force` দিয়ে প্রতিস্থাপন করুন |

## সীমাবদ্ধতা

- Auto Layout সীমা, পটভূমির রং, গোলাকার কোণ ও অ্যানিমেশন পুনরায় তৈরি হয় না।
- নেটওয়ার্ক, ক্যামেরা, মানচিত্র, ওয়েব ভিউ, তারিখ ও টাইমার রূপান্তর হয় না।
- সমতুল্য নেই: `MKMapView`, `WKWebView`, `UIDatePicker`, `UIPickerView`, `UICollectionView`, `UIActivityIndicatorView`, `UIPageControl`, `UIColorWell`, `AVPlayerLayer`, `ARSCNView`।
- রূপান্তরিত UIKit অ্যাপে ৫০টি অবস্থার মান রাখা যায়।
- `UserDefaults`: শুধু পূর্ণসংখ্যা ও বুলিয়ান রাখা হয়।
- React Native ও Expo মডিউল এমন ফাংশনও ডাকে যা Slura এখনও দেয় না: সেগুলো লিখতে হবে।

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
