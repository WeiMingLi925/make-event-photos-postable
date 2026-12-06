# Make Event Photos Postable

[English](README.md) · [使用指南](docs/usage.md#繁體中文) · [MIT 授權](LICENSE)

[![Make Event Photos Postable。同事拿著手機回來交照片，行銷同事指著歪掉的投影和太暗的講者說「這不能發」。](assets/readme-cover.jpg)](https://youtu.be/w0cP7EA_e7A)

> 拿 iPhone 的同事說「我來拍」。一小時後要發新聞稿，照片裡投影歪了，講者又太暗。

這個 AI Skill 專門救活動照。把同事拍回來的整個資料夾交給它。它會讀投影上的字，對照你放進去的議程或簡報，再從同場照片裡找同一頁拍得更清楚的畫面。把講者提亮、投影拉正，整理成新聞稿和社群可以用的照片。

[**交給 AI 助手**](#交給-ai-助手) · [**試跑示範**](#快速開始) · [**查看前後對照**](#實跑範例)

## 25 秒看活動照怎麼救

用同場近照補回投影字、把角落側拍拉正，校正透視時也能限制講者臉部變形。

[**在 YouTube 播放**](https://youtu.be/w0cP7EA_e7A) · [下載 MP4](assets/make-event-photos-postable-promo.mp4?raw=true) · 英文配音與字幕 · [影片素材來源](ASSET-LICENSES.md#繁體中文)

*無聲預覽*

![三組實跑前後對照。投影字恢復可讀、角落側拍的舞台變正，並比較透視校正前後的講者臉部。](assets/promo-preview.gif)

## 交給 AI 助手

1. 在 GitHub 按 **Code → Download ZIP**，下載後解壓縮。
2. 用 **Codex 本機模式（Local）** 開啟專案，讓助手存取活動資料夾。有議程或原始簡報也可以放進去。模型選單若有 **GPT-6.2 Sol**，請選它。
3. 把下面這段話貼到對話。

```text
請照這個專案的 SKILL.md 修這個資料夾裡的活動照。
對照其他照片、議程或簡報，確認投影幕上原本寫的是什麼。
給我一個 ZIP，包含新聞稿主圖、現場全景和適合的社群裁切。
請告訴我哪些檔案用來核對投影片，哪些提供了修復用的像素。
```

你也可以指定要發在 LinkedIn 或 Instagram。助手會依照 [SKILL.md](SKILL.md) 檢查檔案並執行修圖工具。Claude 和 ChatGPT 網頁版的設定與限制請看[助手相容性指南](docs/usage.md#其他-ai-助手)。

## 同一個資料夾怎麼幫照片互相補救

| 放進去的素材 | 用途 |
| --- | --- |
| 同一場活動的照片 | 比對講者、光線、投影角度和看得見的字。 |
| 議程、筆記或簡報 | 核對場次、文字和投影片版本。 |
| 拍得更清楚的同頁照片或原頁匯出檔 | 確認頁面相符之後，用來補回投影細節。 |

AI 助手先挑參照，Python 執行透視、曝光和投影修正，並可另外標記講者臉部來限制變形。選圖清單會列出有做投影片合成的照片及其來源。

## 實跑範例

### 讓同資料夾的照片互相補細節

![遠景的投影文字拍糊、同頁的清楚近照，以及修正後的遠景](assets/same-event-demo.jpg)

*同一頁在近照拍得更清楚，因此能補回遠景的投影細節。這組示範使用真實舞台照片與模擬投影。 [照片來源與授權](ASSET-LICENSES.md)*

[範例資料夾](examples/sample-event)內的[文字議程](examples/sample-event/agenda.txt)用來核對頁面，清楚的 `closer.jpg` 則提供 `wide.jpg` 需要補回的字跡。程式會比對兩張的投影，再讓補入的細節配合遠景投影原有的色調和光線。

### 坐在角落拍 · 把舞台拉正

![從會場角落拍攝，校正舞台透視前後的對照](assets/corner-seat.png)

*舞台線條變得更平，成排的觀眾也保留在畫面中。照片由 Alex Micsik / AGERPRES FOTO 拍攝，OSCE Parliamentary Assembly 提供。 [來源與 CC BY-SA 2.0 授權](ASSET-LICENSES.md)*

### 講者在台上 · 拉正投影並改善原有字跡

![講者與投影修正前後的對照，附文字和臉部特寫](assets/author-perspective.jpg)

*原圖 1,477 × 1,108 像素。投影上緣與水平線的夾角由 4.9° 降至 0.3°，局部對比讓原有字跡更容易讀。臉部選區量得的最大方向性拉伸為 3.9%。 [照片來源與使用條款](ASSET-LICENSES.md)*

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
