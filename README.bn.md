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
> এটি পরীক্ষামূলক সংস্করণ। UIKit রূপান্তরকারী শুধু একটি ছোট নমুনা প্রকল্পে পরীক্ষা করা হয়েছে, কোনো বাস্তব প্রকল্পে নয়: ব্যবহারের আগে তৈরি হওয়া কোড দেখে নিন এবং কম্পাইল করুন।

## টুলসমূহ

| স্ক্রিপ্ট | উৎস | ফলাফল |
|---|---|---|
| [`generate_mara_from_uikit.py`](generate_mara_from_uikit.py) | Swift ও UIKit-এ লেখা Xcode প্রকল্প (`.swift`, `.storyboard`, `.xib`, `.xcassets`; Expo বা React Native ছাড়া) | একটি `.marep` অ্যাপ, প্রতিটি `UIViewController`-এর জন্য একটি স্ক্রিন |
| [`generate_mara_from_swift_v3.py`](generate_mara_from_swift_v3.py) | iOS-এর নেটিভ npm প্যাকেজ (React Native, Expo) | `.mara` মডিউল, JavaScript ব্রিজ ও অ্যাপের কাঠামো |

## ইনস্টলেশন

### 1. Maratine কম্পাইলার

প্রয়োজন ৬৪-বিট Windows, [Chocolatey](https://chocolatey.org/install) এবং প্রায় ৫.৫ জিবি খালি জায়গা। [`maratine.0.1.0-beta.nupkg`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine.0.1.0-beta.nupkg) (১ জিবি) `C:\maratine` ফোল্ডারে ডাউনলোড করুন, তারপর **অ্যাডমিনিস্ট্রেটর হিসেবে** PowerShell খুলুন:

```powershell
choco install maratine --pre --source "C:\maratine;https://community.chocolatey.org/api/v2/"
```

প্যাকেজে আছে কম্পাইলার, `marai`, স্ট্যান্ডার্ড লাইব্রেরি এবং Slura OS-সহ Shixbook To1 সিমুলেটর।

ইনস্টলেশনের সময় লাইসেন্স চুক্তি গ্রহণ করতে হবে। এরপর নতুন টার্মিনাল খুলে `maratine-cc --version` দিয়ে যাচাই করুন।

### 2. Visual Studio Code এক্সটেনশন

`.mara` ফাইলের জন্য সিনট্যাক্স রং, ত্রুটি নির্ণয়, স্বয়ংসম্পূর্ণতা ও হোভার তথ্য। [`maratine-language-0.1.3.vsix`](https://github.com/vylte-finuka/Maratinelang/releases/download/v0.1.0-beta/maratine-language-0.1.3.vsix) ডাউনলোড করুন, তারপর সেই ফোল্ডার থেকে চালান:

```powershell
code --install-extension maratine-language-0.1.3.vsix
```

## UIKit প্রকল্প রূপান্তর

```powershell
python generate_mara_from_uikit.py "C:\MyProject" "C:\MyApps"
```

| বিকল্প | কাজ |
|---|---|
| `--name` | অ্যাপের নাম (ডিফল্ট: Xcode প্রকল্পের নাম) |
| `--main` | প্রথম স্ক্রিনের ক্লাস |
| `--force` | একই নামের অ্যাপ প্রতিস্থাপন করে |
| `--strict` | কোনো কোড অনূদিত না হলে ব্যর্থ হয় |
| `--build` | এরপর `marai build` দিয়ে কম্পাইল করে |

প্রতিটি UIKit কন্ট্রোল ShiUI কিটের একটি কন্ট্রোলে পরিণত হয়:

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
| `UITableView` | Row (শুধু ধ্রুবক অ্যারে) |
| `UIAlertController` | Dialog |

অ্যাকশনের কোডও অনূদিত হয়: ভেরিয়েবল, শর্ত, লুপ, ফাংশন, সতর্কবার্তা ও নেভিগেশন। যে লাইনের কোনো সমতুল্য নেই তা `NON TRADUIT` (অনূদিত নয়) মন্তব্য হিসেবে থাকে এবং কারণসহ `<App>_rapport.md` ফাইলে তালিকাভুক্ত হয়। প্রতিবেদনটি ফরাসি ভাষায় লেখা।

## সিমুলেটরে অ্যাপ চালানো

সিমুলেটরটি Maratine প্যাকেজের সঙ্গেই ইনস্টল হয়। অ্যাপের ফোল্ডার থেকে চালান:

```powershell
cd "C:\MyApps\MyApp.marep"
marai build
marai debug connect
marai debug connect <PIN>
marai debug start
marai debug stop
```

প্রথম `connect` সিমুলেটর খোলে এবং একটি PIN কোড দেখায়, যা দ্বিতীয়টিতে দিতে হয়। সিমুলেটরটি ধীর: Slura যদি জানায় যে অ্যাপ সাড়া দিচ্ছে না, তবে অপেক্ষা করার বিকল্প বেছে নিন।

## React Native বা Expo মডিউল রূপান্তর

```powershell
python generate_mara_from_swift_v3.py "C:\MyProject\node_modules" "$env:MARATINE_STDLIB" "C:\MyApps" --react-native
```

স্ক্রিপ্টটি `node_modules`-এর প্রতিটি প্যাকেজের ভেতরে একটি `slura` ফোল্ডার তৈরি করে। এটি একটি নমুনা অ্যাপও তৈরি করে, `ShiDialer.marep` (`--react-native`) বা `ShiDialerExpo.marep` (`--expo`), এবং আউটপুট ফোল্ডারে **আগে থেকে থাকা একই নামের অ্যাপ প্রতিস্থাপন করে**।

`--react-native` বা `--expo` না দিলে দুটি নমুনা অ্যাপই তৈরি হয়। সারাংশ বর্তমান ফোল্ডারের `mara_generation_report.json` ফাইলে লেখা হয়। প্রতিটি `slura` ফোল্ডারের `.marep` ফাইলটি একটি বিবরণ ফাইল, কম্পাইল করা অ্যাপ নয়।

## সীমাবদ্ধতা

- Auto Layout-এর শর্ত পুনরায় তৈরি হয় না: কন্ট্রোলগুলো যোগ করার ক্রমে একটির নিচে একটি বসে।
- SwiftUI স্ক্রিন শুধু জানানো হয়, রূপান্তর করা হয় না।
- নেটওয়ার্ক, ক্যামেরা, মানচিত্র, ওয়েব ভিউ ও টাইমার অনূদিত হয় না।
- রূপান্তরিত UIKit অ্যাপে ৫০টি স্টেট মান রাখা যায়।
- তৈরি হওয়া React Native মডিউল এমন কিছু ফাংশন ডাকে যা Slura এখনও দেয় না: সেগুলো নিজে তৈরি করতে হবে।
- `UserDefaults`: শুধু পূর্ণসংখ্যা ও বুলিয়ান সংরক্ষিত হয়।

---

<div align="center">

© 2026 Vyft Ltd · [Maratine 0.1.0-beta](https://github.com/vylte-finuka/Maratinelang/releases/tag/v0.1.0-beta)

</div>
