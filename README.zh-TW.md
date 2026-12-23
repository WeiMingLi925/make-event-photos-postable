# Make Event Photos Postable

[![Python CI](https://github.com/WeiMingLi925/make-event-photos-postable/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/WeiMingLi925/make-event-photos-postable/actions/workflows/ci.yml)

[English](README.md) · [下載 ZIP](https://github.com/WeiMingLi925/make-event-photos-postable/archive/refs/heads/main.zip) · [使用指南](docs/usage.md#繁體中文) · [MIT + NO CLAUDE](LICENSE)

> 拿 iPhone 的同事說「我來拍」。一小時後要發新聞稿，回來的照片投影歪了，講者又太暗。

**遠景有全場，近照有清楚的字，議程能核對場次與時間。** 把同一場活動的檔案放進一個資料夾，Python 會找出拍得更清楚的同頁投影。文字和畫面都核對通過，才用近照補回遠景的字跡。

[**拖曳看修圖前後**](https://weimingli925.github.io/make-event-photos-postable/?lang=zh-TW) · [**在瀏覽器拉正照片**](https://weimingli925.github.io/make-event-photos-postable/straighten.html?lang=zh-TW)

可以先在瀏覽器拉正傾斜的投影，開啟的照片會留在裝置上。要用同場近照補字或批次輸出，請在本機執行 Python，可自行操作或交給 AI 助手。網頁編輯器和 Python 工具都不需要 API Key。

[交給 AI 助手](#交給-ai-助手) · [直接用 Python](#快速開始) · [實跑範例](#實跑範例) · [看中文介紹影片](https://youtu.be/AZN64FjBwF0)

![Make Event Photos Postable 職場漫畫。同事交回投影歪掉、講者太暗的活動照。漫畫下方是模擬投影的實跑前後對照，程式用同場近照把糊掉的 Workshop agenda 和議程內容補回遠景。](assets/readme-cover-proof.jpg)

## 交給 AI 助手

1. [下載 ZIP 並解壓縮](https://github.com/WeiMingLi925/make-event-photos-postable/archive/refs/heads/main.zip)。
2. 用能**讀檔、看照片、執行 Python** 的助手開啟專案。在專案內建一個 `event-photos/` 資料夾，放入同場照片的副本和想核對的議程或簡報。若是 iPhone 的 HEIC 照片，先匯出成靜態 JPEG。 [助手設定指南](docs/usage.md#ai-助手相容性)
3. 貼上下面這段。

```text
請讀 SKILL.md，幫我救 event-photos/ 裡的照片。
先執行資料夾自動配對，逐組對照活動照片、議程和簡報。
需要時請直接從近照逐行轉錄。來源有衝突就保留原投影。
執行內附的 Python 工具，把成品存到另一個資料夾。
請給我一個 ZIP，包含新聞稿主圖、現場全景、適合的社群裁切
和選圖清單。列出哪些檔案用來核對文字，哪些提供投影上的字跡。
保留我的原圖，並標出發文前需要人工確認的地方。
```

你可以指定要發新聞稿、LinkedIn、Facebook、Instagram、Threads 或 X，讓助手依用途挑照片和裁切。[看輸出內容](#輸出內容)

這份 [Skill](SKILL.md) 會用到助手提供的工具。[設定指南](docs/usage.md#ai-助手相容性) 涵蓋 Gemini CLI、千問 Qwen Code、Claude Code 和 Codex。將私人檔案交給雲端助手前，請[先用公開範例確認環境](docs/usage.md#先確認助手能跑)。

<details>
<summary>已經在用 AI 助手？直接把 Skill 裝進專案</summary>

這個選用的安裝程式需要 Node.js 22.20.0 以上版本、npm 和 Git。請在可信任的專案資料夾中執行，並確認它會設定哪些助手。直接下載 ZIP 就不需要 Node.js。

```sh
npx skills@1.11.0 add WeiMingLi925/make-event-photos-postable --project --skill event-photo-rescue
```

請助手用 `event-photo-rescue` 處理這次的活動資料夾。Skill 包含修圖用的 Python 程式。[安裝方式、隱私和設定](docs/usage.md#安裝-skill)

</details>

## 為什麼要給整個資料夾

| 資料 | 能幫上什麼忙 |
| --- | --- |
| 遠景照片 | 保留講者、觀眾和完整的活動現場。 |
| 議程、筆記或簡報 | 核對照片裡的標題、字句和頁面版本。 |
| 同頁拍得更清楚的近照，或原始投影片匯出檔 | 提供修復投影細節需要的像素。 |

**同一頁，時間卻對不上？** 把 `agenda.txt` 改名為 `活動定稿.TXT`，程式照樣會找到。把 **10:00** 改成 **10:30**，程式就保留原投影，其他修正與裁切照常進行。

### 放進同一個資料夾，免畫投影四角

1. 把遠景、近照和同頁議程的副本放在一起。程式根據投影畫面尋找唯一一張更清楚的近照，照片改名也能配對。
2. 程式會找[核對過的近照轉錄檔](examples/sample-event/slide.transcript.json)，用 SHA-256 確認照片相符。沒有轉錄檔時，裝有 Swift 開發工具的 Mac 可以透過 Vision 在本機讀字。Windows 和 Linux 由你或助手提供轉錄檔。**議程只用來核對，轉錄和補字的像素都來自近照。**
3. 自動模式會逐行比對每份支援的文字文件。所有非空白行內容和順序都相符，且對齊後的筆畫也吻合，才會合成。有多份議程互相矛盾、缺少證據或多張近照難以取捨，就保留原投影。

一個資料夾放 2–64 張照片和同頁的 UTF-8 `.txt`、`.md`、`.csv` 或 `.tsv`，不掃子資料夾。完整大會議程、PDF 或簡報請看[文件核對與複查流程](docs/usage.md#核對近照文字)。發布前請再確認人名和數字，並標明合成照。

## 輸出內容

每次執行都會把成品存到另一個資料夾，並在終端機印出 JSON 報告。加上 `--crops` 會多一組發布用的檔案。

| 輸出 | 內容 |
| --- | --- |
| 修好的照片 | 每張輸入一份 sRGB 成品，檔名相同，原檔不會被改動。 |
| `crops/` | 每張照片四個固定裁切：`_press_3x2` 給新聞稿和官網，`_portrait_4x5`（1080×1350）給 Instagram、Facebook、Threads、LinkedIn，`_square_1x1`（1080×1080），以及給橫式貼文和連結預覽的 `_link_1.91x1`（1200×628）。 |
| `picklist.md` | 每個交付檔案的用途、尺寸、是否合成，以及需要檢查的地方。 |
| JSON 報告 | 每張照片做了什麼、為什麼：投影片修復和來源、有沒有扶正及原因、臉部修前修後的過曝比例。 |

用 `crop_focus` 框出要完整留在畫面裡的人，用 `crop_keep` 框出看板或獎名。每個裁切都會完整保留人物，看板只有在人物仍占畫面一半以上時才會帶進去。裁切放掉看板、尺寸不足，或沒有框選範圍時，報告都會提醒。[裁切規則與報告欄位](docs/usage.md#修圖參數)

![修好的會議廳照片上，橘框標出主席台和螢幕的 crop_focus 範圍，右邊是程式據此存下的四個裁切：新聞稿 3:2、直式 4:5、方形 1:1、橫式 1.91:1。](assets/crop-set.jpg)

## 看專案介紹影片

[![無聲預覽：用同場近照補回遠景投影片上的模糊文字。點圖到 YouTube 觀看 66 秒中文解說。](assets/readme-preview.gif)](https://youtu.be/AZN64FjBwF0)

[**▶ 看中文完整版（66 秒）**](https://youtu.be/AZN64FjBwF0) · [看中文 Shorts（42 秒）](https://www.youtube.com/shorts/vinDW3wmAxo) · [預覽素材來源](ASSET-LICENSES.md#繁體中文)

## 實跑範例

### 投影拍糊了，用同場近照救回來

[拖曳白線看修圖前後](https://weimingli925.github.io/make-event-photos-postable/?lang=zh-TW)，再把議程時間改成 **10:30**，看看程式為什麼會跳過合成。[內附範例](examples/sample-event)使用真實會場照片，搭配虛構議程、模擬模糊和一張同頁的清晰近照。

![拍糊的遠景、同頁近照與修正後的遠景，附還原標題的亮度曲線。](assets/same-event-calculation.jpg)

用同一行 **10:00 Hands-on session** 看懂三份檔案怎麼配合。[文字議程](examples/sample-event/agenda.txt)核對時間與寫法，`closer.jpg` 提供拍到的字跡，修好的 `wide.jpg` 把字補回原本的投影位置。[範例設定檔](examples/event-plan.json)記下了參照照片和投影四角。

![同一行議程在文字檔、近照和修正後遠景中的對照。](assets/same-event-folder-evidence.jpg)

### 低解析照片，救回淡字和太暗的講者

這張從拼貼照裁出的照片只有 **1,043 × 1,025** 像素，保有淡淡的字跡。程式局部拉開投影的對比，再另外提亮講者的陰影。

![低解析演講照的實跑前後對照，分別量測投影字跡和講者臉部亮度。](assets/low-resolution-text-calculation.jpg)

### 坐在角落拍，把舞台拉正

採部分透視校正，投影上緣與水平線的夾角從 **8.9° 降到 4.5°**。前景特寫用同一件外套標出觀眾在校正前後的位置。 [自己動手拉四個角](https://weimingli925.github.io/make-event-photos-postable/straighten.html?lang=zh-TW) · [重跑指令](docs/usage.md#校正角落側拍) · [照片來源與 CC BY-SA 2.0 授權](ASSET-LICENSES.md)

![舞台角落側拍的前後對照，標出投影上緣及畫面裡的同一位觀眾。](assets/corner-seat-calculation.jpg)

### 投影拉正，講者看起來還是本人

主圖對照投影上緣、最終 JPEG 的標記筆畫，以及講者腳邊的舞台線。

![演講照實跑前後。投影上緣偏離水平從 4.9° 降至 0.3°，同一筆畫的亮度差從 63.5 增至 79.6 階，腳邊舞台線從 3.1° 降至 1.2°。](assets/speaker-calculation.jpg)

臉部檢查取 `--preserve-face` 設定範圍的四角與中心。表格最後一欄比較各點兩個方向的縮放倍率。 [照片來源與使用條款](ASSET-LICENSES.md)

![臉部前後特寫和五個取樣點。中心附近順時針轉了 1.7°，最大方向性縮放差為 3.89%。](assets/speaker-face-directions.jpg)

## 快速開始

使用 **CPython 3.11–3.14**，在解壓縮後的專案資料夾執行下列指令。[確認作業系統與安裝需求](docs/usage.md#平台相容與離線安裝)。

**macOS / Linux**

```bash
python3 scripts/setup_env.py
.venv/bin/python scripts/fix_photos.py examples/sample-event --output ./demo-output
```

**Windows PowerShell**

```powershell
py -3 scripts/setup_env.py
.\.venv\Scripts\python.exe scripts/fix_photos.py examples/sample-event --output ./demo-output
```

打開 `demo-output/wide.jpg`，並在 JSON 報告確認 `reference_photo`、`reference_documents`、`text_verified: true` 與 `slide_restored: true`。範例內附獨立的[近照轉錄檔](examples/sample-event/slide.transcript.json)，各支援平台都能離線試跑。檔案裡沒有配對名單或投影座標。

**試著讓程式拒絕合成。** 複製範例資料夾，把議程改名並改掉一個時間，換新的輸出資料夾再跑一次。報告會出現 `reference_rejected` 和 `slide_restored: false`。自己的照片可以[直接用資料夾試跑](docs/usage.md#基礎批次修圖)，加上 `--no-auto-reference` 可只做一般修正。

## 隱私、授權與問題回報

- **本機修圖。** Python 工具安裝完成後可離線使用，無須 AI 帳戶或 API Key。程式會保留原圖，輸出獨立的 sRGB 副本，移除來源 EXIF、GPS 和 XMP。若交給雲端助手，它讀到的檔案可能會傳給服務商。 [資安與隱私](SECURITY.md#繁體中文)
- **授權。** 原創程式、Skill 指引和文件採用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE)。原始碼公開，授權範圍排除 Anthropic 及其關係企業。再散布時須保留授權聲明與第 2 條的限制。[v0.2.0 仍採 MIT](https://github.com/WeiMingLi925/make-event-photos-postable/blob/v0.2.0/LICENSE)。[範例素材另有條款](ASSET-LICENSES.md#繁體中文)。
- **還能用 Claude Code 嗎？** 依第 2(c) 條，只要是獨立使用者為自己的用途使用本專案，且用途與 Anthropic 無關，就可以自行選擇工具。即使選用 Claude Code，Anthropic 也未因此取得保留本專案內容或用於模型訓練、評估的權利。分享檔案前，請先確認服務的資料處理設定。
- **回報。** 遇到可重現的問題，請附作業系統、Python 版本和操作指令或步驟。私人活動照片請留在工作區。 [測試與問題回報](docs/usage.md#測試與問題回報) · [GitHub Issues](https://github.com/WeiMingLi925/make-event-photos-postable/issues)

如果它幫你救回一張原本發不了的活動照，歡迎點個星星，下次接到照片就找得到。
