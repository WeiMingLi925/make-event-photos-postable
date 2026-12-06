# Make Event Photos Postable

[English](README.md) · [使用指南](docs/usage.md#繁體中文) · [MIT 授權](LICENSE)

![Make Event Photos Postable。同事拿著手機回來交照片，行銷同事指著歪掉的投影和太暗的講者說「這不能發」。漫畫下方展示實跑成果，投影上緣由偏離水平 4.9 度降至 0.3 度。](assets/readme-cover-proof.jpg)

> 拿 iPhone 的同事說「我來拍」。一小時後要發新聞稿，照片裡投影歪了，講者又太暗。

這個 AI Skill 專門救活動照。把同事拍回來的整個資料夾交給它。它會讀投影上的字，對照你放進去的議程或簡報，再從同場照片裡找同一頁拍得更清楚的畫面。把講者提亮、投影拉正，整理成新聞稿和社群可以用的照片。

[**交給 AI 助手**](#交給-ai-助手) · [**試跑示範**](#快速開始) · [**查看前後對照**](#實跑範例)

## 25 秒看活動照怎麼救

用同場近照補回投影字、把角落側拍拉正，校正透視時也能限制講者臉部變形。

[![投影補字和兩組透視修正的動圖。點擊前往 YouTube 看完整版。](assets/readme-preview.gif)](https://youtu.be/w0cP7EA_e7A)

[**▶ 到 YouTube 看有聲版**](https://youtu.be/w0cP7EA_e7A) · 英文配音與字幕 · [影片素材來源](ASSET-LICENSES.md#繁體中文)

## 交給 AI 助手

可以用 **Gemini CLI**、**千問 Qwen Code**、**Claude Code**、**Codex**，或其他能讀專案資料夾、看照片並執行 Python 的助手。這些助手都讀同一份 [SKILL.md](SKILL.md)。

**也可以直接用 Python。** 批次修圖或套用已準備好的修圖設定，請見[命令列快速開始](#快速開始)。安裝後可在本機修圖，無須 AI 帳戶或 API Key。

1. 在 GitHub 按 **Code → Download ZIP**，下載後解壓縮。
2. 用你的助手開啟解壓後的專案，或在該資料夾啟動助手的終端機版本。讓助手存取活動照片，以及你想讓它對照的議程或簡報。[查看各助手的開啟方式](docs/usage.md#ai-助手相容性)。
3. 把下面這段話貼到對話。

```text
請先讀這個專案的 SKILL.md，照裡面的方式修我活動資料夾的照片。
對照其他照片、議程或簡報，確認投影幕上原本寫的是什麼。
請執行內附的 Python 修圖程式，保留我的原圖。
給我一個 ZIP，包含新聞稿主圖、現場全景和適合的社群裁切。
請告訴我哪些檔案用來核對投影片，哪些提供了修復用的像素。
```

你也可以指定要發在 LinkedIn 或 Instagram。第一次用某個助手，或是用網頁版時，建議[先跑內附示範](docs/usage.md#先確認助手能跑)。你也可以[直接用 Python 跑示範](#快速開始)。

## 同一個資料夾怎麼幫照片互相補救

| 放進去的素材 | 用途 |
| --- | --- |
| 同一場活動的照片 | 比對講者、光線、投影角度和看得見的字。 |
| 議程、筆記或簡報 | 核對場次、文字和投影片版本。 |
| 拍得更清楚的同頁照片或原頁匯出檔 | 確認頁面相符之後，用來補回投影細節。 |

AI 助手先挑參照，Python 執行透視、曝光和投影修正，並可另外標記講者臉部來限制變形。選圖清單會列出有做投影片合成的照片及其來源。

## 實跑範例

### 遠景投影拍糊了，用同資料夾的近照救回來

![對照投影拍糊的遠景、同頁清楚近照與修正成品，並放大標記的標題和前後亮度曲線](assets/same-event-calculation.jpg)

![同一行 10:00 Hands-on session 在文字議程、近照和修正後的遠景中逐一對照](assets/same-event-folder-evidence.jpg)

AI 助手用[文字議程](examples/sample-event/agenda.txt)核對 **10:00 Hands-on session** 的時間和寫法。[範例設定檔](examples/event-plan.json)指定 `closer.jpg` 提供照片裡的字跡。Python 驗證投影畫面相符後，把近照對齊投影並融入原有光線，輸出修好的 `wide.jpg`。標題的亮度差幅從 **8 增至 47 階**。這組使用真實舞台照片和模擬投影。 [照片來源與授權](ASSET-LICENSES.md)

### 低解析演講照，讓原本拍到的投影字更清楚

![低解析演講照的前後對照，投影上標出同一行原有字跡和亮度曲線，並放大講者提亮後的臉部細節](assets/low-resolution-text-calculation.jpg)

原圖是從拼貼照裁出的 **1,043 × 1,025** 像素照片。程式局部拉開螢幕的對比，加強原本拍到的淡字，並另外提亮講者臉上的陰影。虛線框內同一塊臉部區域，在 0–255 的亮度刻度上平均從 **48 升到 75**。沿著標記的同一行字取樣，亮度差幅從 **38 增至 62 階**。 [照片來源與使用條款](ASSET-LICENSES.md)

### 坐在角落拍，舞台也能拉正

![會場舞台的校正前後，標出投影四角、實測角度與同一位前景觀眾](assets/corner-seat-calculation.jpg)

投影上緣與水平線的夾角從 **8.9° 降到 4.5°**。以相同的 300 像素水平寬度來看，投影上緣的高低差從 **47 降到 23 像素**。前景用同一件外套標出校正後仍在構圖中的觀眾。 [重跑指令](docs/usage.md#校正角落側拍) · [照片來源與 CC BY-SA 2.0 授權](ASSET-LICENSES.md)

### 投影拉正，講者看起來還是本人

![投影校正前後，附指定筆畫放大的亮度曲線、眼鼻嘴對位標記，以及講者腳邊的舞台邊線對照](assets/speaker-calculation.jpg)

原圖只有 **1,477 × 1,108** 像素。投影上緣與水平線的夾角從 **4.9° 降到 0.3°**。講者腳邊的舞台邊線也從 **3.1° 降到 1.2°**。標記處的筆畫與背景亮度差從 **64 增至 86 階**。兩張臉部特寫維持同倍率，並標出對應的眼、鼻、嘴。臉部區域取五點量測，最大拉伸為 **3.9%**。 [照片來源與使用條款](ASSET-LICENSES.md)

## 快速開始

在專案資料夾執行以下指令。請用標準版 **CPython 3.11–3.14**，並確認你的[作業系統符合套件需求](docs/usage.md#平台相容與離線安裝)。

**macOS / Linux**

```bash
python3 scripts/setup_env.py
.venv/bin/python scripts/fix_photos.py examples/sample-event --event-plan examples/event-plan.json --output ./demo-output
```

**Windows PowerShell**

```powershell
py -3 scripts/setup_env.py
.\.venv\Scripts\python.exe scripts/fix_photos.py examples/sample-event --event-plan examples/event-plan.json --output ./demo-output
```

打開 `demo-output/wide.jpg`。終端機的 JSON 報告會列出參照圖 `closer.jpg`，並標示為同場投影片合成。重跑時請用新的輸出資料夾。[使用指南](docs/usage.md#命令列範例)有批次修自己的活動照片、使用原始投影片和調整修圖參數的指令。

## 資安與授權

套件安裝完後，Python 工具在本機離線修圖。它會輸出獨立的 sRGB 副本，移除來源 EXIF、GPS 和 XMP。程式與文件由 **WEI-MING LI** 以 MIT 授權。範例照片各自列有來源與使用條款。 [資安政策](SECURITY.md) · [MIT 授權](LICENSE) · [素材來源與使用條款](ASSET-LICENSES.md)

安裝或修圖遇到問題時，可以提供作業系統、Python 版本，以及能重現問題的指令或步驟。 [測試與問題回報](docs/usage.md#測試與問題回報)

如果它幫你救到一張能發的照片，給專案一顆星，下次活動要趕稿時比較好找。
