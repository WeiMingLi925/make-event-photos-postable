# Usage guide

[Back to the README](../README.md) · [繁體中文](#繁體中文)

- [Platform and offline setup](#platform-and-offline-setup)
- [AI assistant compatibility](#other-ai-assistants)
- [Command-line examples](#command-line-examples)
- [Correction controls](#correction-controls)
- [Tests and reporting](#tests-and-reporting)

## Platform and offline setup

Use standard **CPython 3.11–3.14**. The pinned dependencies publish wheels for the platforms below. The demo has run on Apple Silicon and Linux x86-64. Windows and Intel Mac support is based on checking published wheels.

| System | Pinned wheel availability |
| --- | --- |
| macOS | macOS 15 or newer, Apple Silicon and Intel |
| Linux | glibc 2.27 or newer, x86-64 and ARM64 |
| Windows | x64, ARM64, and x86, with matching CPython architecture |

macOS 14 and Alpine Linux lack a matching OpenCV wheel at the pinned version. Use an environment with a compatible binary wheel. [OpenCV wheels](https://pypi.org/project/opencv-python-headless/5.1.0.95/#files) · [Pillow wheels](https://pypi.org/project/Pillow/13.0.0/#files)

For an offline computer, start on a connected machine with the **same OS, CPU architecture, and Python minor version**. From the project directory, run the first command there. Copy the resulting `wheels` directory to the offline project's directory and run the second command there. On Windows, use `py -3` in place of `python3`.

```bash
python3 scripts/setup_env.py --download-wheels ./wheels
python3 scripts/setup_env.py --wheelhouse ./wheels
```

Either install mode verifies the same pinned hashes. Install as your ordinary account in a project directory you can write to. [Security policy](../SECURITY.md)

## Other AI assistants

**Codex Local** is the recommended workflow. Open the project folder and choose **GPT-6.2 Sol** if available. A compatible assistant needs to read the event files, inspect images, and execute the bundled Python tool. [Codex Local](https://learn.chatgpt.com/docs/environments/modes) · [Model guide](https://learn.chatgpt.com/docs/model-selection)

**Claude Sonnet 5.5** · With **Create and edit files** enabled, try importing the packaged `event-photo-rescue.zip` under **Customize → Skills**. Run the demo before sending your own photos. [Sonnet 5.5](https://www.anthropic.com/claude-sonnet-5-5) · [Claude Skills setup](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

<details>
<summary>ChatGPT on the web · dependency check and demo prompt</summary>

In the tested GPT-6.2 Medium chat, Data Analysis opened the standard ZIP, but its Pillow 12.3.0 could not run the bundled script. The same chat ran the demo after installing three matching PyPI wheels offline with the original SHA-256 hashes. That runtime was Linux x86-64 with CPython 3.13. [Model picker](https://help.openai.com/en/articles/20001354-gpt-6-and-other-models-in-chatgpt) · [Data Analysis](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt)

1. Attach the project ZIP in a chat that has Data Analysis. Start with the demo files in the ZIP. [ZIP upload support](https://help.openai.com/en/articles/8555545-uploading-files-and-audio-to-chatgpt)
2. If the environment is missing packages, supply compatible wheels prepared with the [offline setup](#platform-and-offline-setup). Ask the chat to install them through `scripts/setup_env.py --wheelhouse WHEEL_DIRECTORY` before running the demo.
3. Paste the request below. Check for a downloadable `wide.jpg` and a JSON report with `status: saved` and `closer.jpg` as the reference. Use the [local workflow](../README.md#use-with-an-ai-assistant) if the environment blocks the demo.

```text
Open the attached ZIP with Data Analysis and read SKILL.md.
Run scripts/fix_photos.py on examples/sample-event using
--event-plan examples/event-plan.json --output demo-output.
Give me the actual demo-output/wide.jpg and the script's JSON report.
If the ZIP, Python, or dependencies are unavailable, tell me which step is blocked.
```

Hosted attachments follow the provider's data policy. [Security and privacy](../SECURITY.md)

</details>

## Command-line examples

From the project directory, run [setup](../README.md#quick-start) first. On Windows, replace `.venv/bin/python` with `.\.venv\Scripts\python.exe` and put any continued commands on one line.

### Basic pass on an event folder

Replace `../event-photos` with the folder containing your JPEG, PNG, or WebP originals. Quote paths containing spaces.

```bash
.venv/bin/python scripts/fix_photos.py ../event-photos --output ./rescued
```

Output files are saved separately, and processing details appear as JSON in the terminal. Give each new run a fresh output directory.

### Test same-folder references with the bundled demo

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event --event-plan examples/event-plan.json --output ./demo-output
```

To make a plan for your own batch, copy the [demo plan](../examples/event-plan.json), use the exact photo filenames, and mark the same page in both photos. Coordinates are percentages of each orientation-corrected image, in top-left, top-right, bottom-right, bottom-left order. Unlisted photos receive the basic pass. If the page match is weak, the tool keeps the other corrections and reports the rejected reference.

### Restore a supplied slide export

Use the matching page and revision, exported as PNG. Mark its position in the photo. The report records the slide filename and labels the output as an original slide composite.

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event/wide.jpg --output ./slide-output --keep-color --no-faces \
  --slide examples/workshop-agenda.png --slide-quad 42 36.1 63.3 36 63.8 61.5 41.8 61.8 --slide-strength 0.91
```

### Correct a corner-seat photo

The stage gets a partial perspective correction. [See the comparison](../assets/corner-seat.png) and [photo credit](../ASSET-LICENSES.md).

```bash
.venv/bin/python scripts/fix_photos.py examples/corner-seat.jpg --output ./corner-output --keep-color --no-faces \
  --perspective 57.6 44.0 89 36.6 89.6 48.6 57.9 52.8 --perspective-strength 0.5
```

## Correction controls

| Photo problem | What to try |
| --- | --- |
| Dark room or speaker | Use `--shadow-lift` for the frame or `--subject` for the speaker. Match exposure across similar frames under the same lighting. |
| Deliberate stage lighting | Use `--keep-color` to retain the stage colors. |
| Faint strokes, a color cast, or near-white highlights | Outline the screen with `--screen`. Use `--screen-text` for existing strokes, `--screen-white` with a known neutral patch, or `--screen-glare` for surviving highlight detail. |
| Tilted screen and a speaker near the edge | Mark the screen corners with `--perspective`, the speaker’s body with `--protect`, and the face with `--preserve-face`. |
| The same page is clearer in another file | Supply a verified sibling `reference` in the event plan or an exact `--slide` export. Preserve uncertain wording and label the composite. |

Report a slide composite in the caption or pick list for documentary use.

## Tests and reporting

After setup, run the included tests from the project directory. On Windows use `.\.venv\Scripts\python.exe`.

```bash
.venv/bin/python -m unittest discover -s tests
```

For an issue, include the system, Python version, the command used, and relevant lines from the JSON report. Remove personal paths and use a photo you have permission to share. For security issues, follow [SECURITY.md](../SECURITY.md).

---

## 繁體中文

[回繁體中文首頁](../README.zh-TW.md) · [English](#usage-guide)

- [平台相容與離線安裝](#平台相容與離線安裝)
- [其他 AI 助手](#其他-ai-助手)
- [命令列範例](#命令列範例)
- [修圖參數](#修圖參數)
- [測試與問題回報](#測試與問題回報)

### 平台相容與離線安裝

請用標準版 **CPython 3.11–3.14**。下表列的是固定版本套件的 wheel 適用範圍。示範已在 Apple Silicon 和 Linux x86-64 跑過。Windows 和 Intel Mac 已核對上游釋出的 wheel。

| 系統 | 固定版本的 wheel 適用範圍 |
| --- | --- |
| macOS | macOS 15 以上，Apple Silicon 和 Intel |
| Linux | glibc 2.27 以上，x86-64 和 ARM64 |
| Windows | x64、ARM64 和 x86，請搭配相同架構的 CPython |

macOS 14 和 Alpine Linux 缺少目前固定版本的 OpenCV wheel。請用有相容二進位套件的環境。 [OpenCV wheel](https://pypi.org/project/opencv-python-headless/5.1.0.95/#files) · [Pillow wheel](https://pypi.org/project/Pillow/13.0.0/#files)

離線安裝時，先找一台**作業系統、處理器架構與 Python 次版本相同**且可連網的電腦。在那台電腦的專案資料夾跑第一行。把產生的 `wheels` 資料夾複製到離線電腦的專案後，再跑第二行。Windows 用 `py -3` 取代 `python3`。

```bash
python3 scripts/setup_env.py --download-wheels ./wheels
python3 scripts/setup_env.py --wheelhouse ./wheels
```

兩種安裝都會驗證同一份固定版本和雜湊。用一般帳號，在自己可以寫入的專案資料夾安裝即可。 [資安政策](../SECURITY.md)

### 其他 AI 助手

**Codex 本機模式（Local）**是建議流程。開啟專案資料夾，模型選單若有 **GPT-6.2 Sol** 就選它。要使用這套流程，助手需要能讀取你提供的活動檔案、檢視照片並執行修圖程式。 [Codex 本機模式](https://learn.chatgpt.com/docs/environments/modes) · [模型選擇](https://learn.chatgpt.com/docs/model-selection)

**Claude Sonnet 5.5** · 開啟**建立與編輯檔案**後，可在 **Customize → Skills** 試著匯入打包好的 `event-photo-rescue.zip`。先跑範例，再提供自己的照片。 [Sonnet 5.5](https://www.anthropic.com/claude-sonnet-5-5) · [Claude Skills 設定](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

<details>
<summary>ChatGPT 網頁版 · 套件相容性與試跑指令</summary>

在 GPT-6.2 Medium 的實測對話中，「資料分析」能開啟標準 ZIP，但內建的 Pillow 12.3.0 跑不了包內程式。同一個對話用原本的 SHA-256 雜湊鎖離線安裝三個相符的 PyPI wheel 後，成功跑完範例。該環境是 Linux x86-64、CPython 3.13。 [模型選擇](https://help.openai.com/en/articles/20001354-gpt-6-and-other-models-in-chatgpt) · [資料分析](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt)

1. 在能用「資料分析」的對話附上專案 ZIP，先用 ZIP 裡的示範照片。 [ZIP 附件說明](https://help.openai.com/en/articles/8555545-uploading-files-and-audio-to-chatgpt)
2. 如果環境缺套件，依[離線安裝說明](#平台相容與離線安裝)準備相容的 wheel，請助手先用 `scripts/setup_env.py --wheelhouse WHEEL_DIRECTORY` 安裝。
3. 貼上下面的指令。確認有可下載的 `wide.jpg`，以及 JSON 報告的 `status: saved` 和參照檔 `closer.jpg`。如果環境卡住，請用[本機流程](../README.zh-TW.md#交給-ai-助手)。

```text
請用資料分析打開附上的 ZIP，先讀 SKILL.md。
用 scripts/fix_photos.py 跑 examples/sample-event，
加上 --event-plan examples/event-plan.json --output demo-output。
給我實際輸出的 demo-output/wide.jpg 和程式的 JSON 報告。
如果 ZIP、Python 或套件無法使用，請直接說卡在哪一步。
```

上傳到雲端的附件依該服務的資料政策處理。 [資安與隱私](../SECURITY.md)

</details>

### 命令列範例

在專案資料夾先完成[安裝](../README.zh-TW.md#快速開始)。Windows 請以 `.\.venv\Scripts\python.exe` 代替 `.venv/bin/python`，用反斜線換行的指令合併成一行。

#### 基礎批次修圖

把 `../event-photos` 換成存放 JPEG、PNG 或 WebP 原圖的資料夾，路徑有空格就加引號。

```bash
.venv/bin/python scripts/fix_photos.py ../event-photos --output ./rescued
```

成品分開儲存，終端機會列出 JSON 處理報告。每次重跑請用新的輸出資料夾。

#### 試跑同場照片互補

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event --event-plan examples/event-plan.json --output ./demo-output
```

要用在自己的活動，可以複製[示範設定檔](../examples/event-plan.json)，填入照片的實際檔名，在兩張照片上各標出同一頁。座標是影像依 EXIF 轉正後的百分比，依序為左上、右上、右下、左下。設定檔未列出的照片會跑基礎修正。頁面吻合度不足時，程式會保留其他修正，並回報參照未採用。

#### 使用原始投影片匯出檔

將同一頁、同版本的原始簡報匯出成 PNG，標記它在照片裡的位置。報告會記錄匯出檔名，並標示成品為原始投影片合成。

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event/wide.jpg --output ./slide-output --keep-color --no-faces \
  --slide examples/workshop-agenda.png --slide-quad 42 36.1 63.3 36 63.8 61.5 41.8 61.8 --slide-strength 0.91
```

#### 校正角落側拍

這個範例會部分校正舞台透視。 [前後對照](../assets/corner-seat.png) · [照片來源](../ASSET-LICENSES.md)

```bash
.venv/bin/python scripts/fix_photos.py examples/corner-seat.jpg --output ./corner-output --keep-color --no-faces \
  --perspective 57.6 44.0 89 36.6 89.6 48.6 57.9 52.8 --perspective-strength 0.5
```

### 修圖參數

| 照片問題 | 使用方式 |
| --- | --- |
| 全場或講者太暗 | 用 `--shadow-lift` 提亮全圖，或用 `--subject` 調整講者。光線與構圖相近的照片才一起匹配曝光。 |
| 要保留舞台燈色 | 用 `--keep-color` 保留舞台原本的色調。 |
| 字太淡、投影偏色或亮部接近白色 | 先用 `--screen` 圈出投影。用 `--screen-text` 加強原有筆畫、用 `--screen-white` 取已知中性色，或用 `--screen-glare` 拉開仍保留的亮部層次。 |
| 投影幕歪，講者又靠近邊緣 | 用 `--perspective` 標投影幕四角、`--protect` 標講者全身，再用 `--preserve-face` 限制臉部比例變化。 |
| 同一頁在其他檔案比較清楚 | 活動設定檔可填已確認的同場 `reference`，也可用 `--slide` 提供同頁匯出檔。辨識不清的字保留原狀，有合成的成品要標記來源。 |

用於紀錄或新聞稿時，請在圖說或選圖清單標明投影片合成。

### 測試與問題回報

安裝後，在專案目錄執行內附測試。Windows 請用 `.\.venv\Scripts\python.exe`。

```bash
.venv/bin/python -m unittest discover -s tests
```

一般問題請附作業系統、Python 版本、執行指令及相關的 JSON 報告內容。先移除個人路徑，照片請用你有權分享的檔案。資安問題依 [SECURITY.md](../SECURITY.md) 回報。
