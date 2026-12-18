# Usage guide

[Back to the README](../README.md) · [繁體中文](#繁體中文)

- [Try it in your browser](#try-it-in-your-browser)
- [Platform and offline setup](#platform-and-offline-setup)
- [AI assistant compatibility](#ai-assistant-compatibility)
- [Command-line examples](#command-line-examples)
- [Correction controls](#correction-controls)
- [Tests and reporting](#tests-and-reporting)

## Try it in your browser

[Drag the comparison line](https://weimingli925.github.io/make-event-photos-postable/) over the projection. The photos are saved Python results. Change **10:00** to **10:30** to see the run that rejected the reference. [Try the corner-seat shot](https://weimingli925.github.io/make-event-photos-postable/#stage) for a perspective example.

1. Open the [perspective editor](https://weimingli925.github.io/make-event-photos-postable/straighten.html). Start with the sample or open one local still JPEG or PNG. The editor keeps the pixels on this device.
2. Move points **1–4** clockwise around one flat screen, starting at the top left. Drag a point, or select it and tap its destination. Arrow keys move it by 0.1 percentage point. Hold Shift for 1 point.
3. Set the strength. For one face, put **A** at its upper left and **B** at its lower right. The editor checks directional scale at the four corners and center of the box. It can reduce the requested strength to keep the largest sampled difference within 4%. Inspect the actual face, stage and edges.
4. Save a JPEG copy (long edge up to 2,560 px) or download `event-plan.json` to reproduce the geometry at source resolution. Save before changing languages or leaving the page.

To use that plan, [set up Python](#platform-and-offline-setup), put a copy of the **original** in a new `event-photos/` folder, and keep the same filename. Place the plan in the project root. The command processes every supported image in the input folder. On Windows, use `.\.venv\Scripts\python.exe`.

```bash
.venv/bin/python scripts/fix_photos.py event-photos --event-plan event-plan.json --output rescued
```

Browser and Python resampling differ. Review the full-size result before publishing. The [browser privacy notes](../SECURITY.md#browser-editor) explain file limits and what the plan contains.

## Platform and offline setup

Use standard **CPython 3.11–3.14**. The pinned dependencies publish wheels for the platforms below. The demo has run on Apple Silicon and Linux x86-64. Windows and Intel Mac support is based on checking published wheels.

| System | Pinned wheel availability |
| --- | --- |
| macOS | macOS 15 or newer, Apple Silicon and Intel |
| Linux | glibc 2.27 or newer, x86-64 and ARM64 |
| Windows | x64, ARM64, and x86, with matching CPython architecture |

macOS 14 and Alpine Linux lack a matching OpenCV wheel at the pinned version. Use an environment with a compatible binary wheel. [OpenCV wheels](https://pypi.org/project/opencv-contrib-python-headless/5.1.0.95/#files) · [Pillow wheels](https://pypi.org/project/Pillow/13.0.0/#files)

**Upgrading an existing copy?** Rerun `python3 scripts/setup_env.py` to enable automatic face lightening. Setup verifies the new wheels before removing conflicting OpenCV packages from the project's dedicated `.venv`. For offline upgrades, refresh the wheels first.

For an offline computer, start on a connected machine with the **same OS, CPU architecture, and Python minor version**. From the project directory, run the first command there. Copy the resulting `wheels` directory to the offline project's directory and run the second command there. On Windows, use `py -3` in place of `python3`.

```bash
python3 scripts/setup_env.py --download-wheels ./wheels
python3 scripts/setup_env.py --wheelhouse ./wheels
```

Either install mode verifies the same pinned hashes. Install as your ordinary account in a project directory you can write to. [Security policy](../SECURITY.md)

<a name="other-ai-assistants"></a>

## AI assistant compatibility

The same [SKILL.md](../SKILL.md) describes the workflow for every assistant. The assistant reads the event files, compares photos and slide wording, and prepares the edit plan. The bundled Python tool applies that plan locally. You can also [run Python directly](#command-line-examples) to discover matching slides or apply a plan you supply. The project does not require an AI API key.

For the assistant workflow, use a session with file access, image input, and permission to run Python. Sign in or configure the assistant using the method supported by that service. In Gemini CLI, review the workspace trust prompt for the project folder before allowing it to run tools.

### Install the skill

The [ZIP workflow](../README.md#use-with-an-ai-assistant) works without Node.js. If you already use an agent, run the optional installer from a trusted project folder with Node.js 22.20.0 or newer, npm and Git.

```sh
npx skills@1.11.0 add WeiMingLi925/make-event-photos-postable --project --skill event-photo-rescue
```

This pins the installer version. It fetches the current project from GitHub. Check the destination and review [SKILL.md](../SKILL.md) before enabling it. The [installer](https://github.com/vercel-labs/skills#telemetry) can send usage and security-audit requests. Set `DISABLE_TELEMETRY=1` in your environment before running it to turn off both.

Ask the agent to find the installed `event-photo-rescue` folder and run `scripts/setup_env.py` there with a supported Python. Keep private photos and outputs in a separate workspace. Test with the included examples first. Installing a skill does not grant an assistant image input or command execution.

### Open the project in your assistant

| Assistant | How to start |
| --- | --- |
| Gemini CLI | Open a terminal in the unzipped project and run `gemini`. Let its file tools read the supplied photos and approve the Python command when prompted. [Quickstart and sign-in](https://geminicli.com/docs/get-started/) · [Image support](https://geminicli.com/docs/tools/file-system/) |
| Qwen Code | Open a terminal in the project and run `qwen`. Use a configured provider that supports image input and tool use. [Quickstart](https://qwenlm.github.io/qwen-code-docs/en/users/quickstart/) · [Authentication options](https://qwenlm.github.io/qwen-code-docs/en/users/configuration/auth/) · [Image support](https://qwenlm.github.io/qwen-code-docs/en/developers/tools/file-system/) |
| Claude Code | Open this project as a local folder in Claude Code on desktop, or run `claude` from the project directory. [Desktop](https://code.claude.com/docs/en/desktop) · [CLI quickstart](https://code.claude.com/docs/en/quickstart) · [Image support](https://code.claude.com/docs/en/tools-reference) |
| Codex | Open the project with **This computer** in the desktop app, or start `codex` from the project directory. [Desktop environments](https://learn.chatgpt.com/docs/environments/modes) · [CLI](https://developers.openai.com/codex/cli) |

If the assistant can only see files inside the project directory, place a copy of the photos and the relevant agenda or slides in an `event-photos` folder there. Point the assistant at that folder. Use a separate output folder and review any requests to read files or run commands. The Python edits can run locally after setup. An assistant that uses a hosted model may send the files it reads to that provider. [Security and privacy](../SECURITY.md)

### Check your setup

Start with the bundled demo when trying a new assistant or a hosted session. The same prompt works in each assistant.

```text
Read SKILL.md. Use the existing pinned Python setup, or run scripts/setup_env.py
if the dependencies are missing. Open wide.jpg and closer.jpg in
examples/sample-event with a built-in image reader such as Read, read_file,
or view_image. Tell me the heading you can read in closer.jpg.
Run scripts/fix_photos.py on examples/sample-event with
--event-plan examples/event-plan.json --output demo-output.
Open demo-output/wide.jpg with your image-reading tool and compare its slide
with the original. Give me the actual output JPEG and the JSON report.
If an image, Python, or a dependency is unavailable, tell me which step is blocked.
```

Use a fresh output path if `demo-output` already exists. Check the report for `status: saved`, `slide_restored: true`, and `reference_photo: closer.jpg` on the wide shot. Then point the assistant at your own event photos and use the [README prompt](../README.md#use-with-an-ai-assistant). If your chat can inspect files but cannot run Python, ask it for a shortlist and an event plan, then run the [command-line workflow](#command-line-examples) with the plan.

<details>
<summary>Hosted chats and file tools</summary>

A hosted chat needs ZIP access, Python execution with the pinned dependencies, and downloadable outputs. Upload only files you intend to share with that service. Try the bundled demo before using your own photos. In Claude on the web, use a session with file creation and code execution enabled and follow [Claude's custom skill instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude) if you want to import the skill.

In one tested ChatGPT Data Analysis session, the ZIP opened and the demo ran after installing three matching offline wheels. Its preinstalled Pillow was incompatible with the project lock. If a hosted session is missing packages and allows their installation, prepare compatible wheels with the [offline setup](#platform-and-offline-setup) and ask it to run `scripts/setup_env.py --wheelhouse WHEEL_DIRECTORY` before running the demo. [ChatGPT Data Analysis](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt)

</details>

## Command-line examples

From the project directory, run [setup](../README.md#quick-start) first. On Windows, replace `.venv/bin/python` with `.\.venv\Scripts\python.exe` and put any continued commands on one line.

### Basic pass on an event folder

Replace `../event-photos` with the folder containing your JPEG, PNG, or WebP originals. Quote paths containing spaces.

```bash
.venv/bin/python scripts/fix_photos.py ../event-photos --output ./rescued
```

Use a fresh output folder. A single input directory starts automatic matching for 2–64 visible JPEG, PNG or WebP photos, without a plan. It compares screen shapes, relative size, sharpness and rectified image detail. A clipped screen, a tiny projection or multiple matching close-ups may need [manual corners](#test-same-folder-references-with-the-bundled-demo). Split larger batches by session. Multiple input directories and single-file runs do not search for siblings.

Use `--no-auto-reference` to skip discovery or `--no-ocr` to disable macOS text recognition while retaining reviewed transcripts. An explicit `--event-plan` controls pairing for the entire batch. Only its designated photos use references. Use a fresh folder for each session and corrections in a separate output folder.

### Test same-folder references with the bundled demo

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event --event-plan examples/event-plan.json --output ./demo-output
```

To make a plan for your own batch, copy the [demo plan](../examples/event-plan.json), use the exact photo filenames, and mark the same page in both photos. Coordinates are percentages of each orientation-corrected image, in top-left, top-right, bottom-right, bottom-left order. Unlisted photos receive the basic pass. If the page match is weak, the tool keeps the other corrections and reports the rejected reference.

### Check reference text

**Automatic matching.** Give the tool one flat folder containing just the relevant photos and text for a slide. It scans visible UTF-8 `.txt`, `.md`, `.csv` and `.tsv` files regardless of basename or extension case. Plain text and Markdown are compared line by line, including any markup. For CSV and TSV, cells in a row are joined with spaces. All nonempty lines must match, in order, in **each** file. It normalizes Unicode and whitespace, keeping times, punctuation and names intact. A second conflicting copy blocks replacement. Split unrelated sessions before running. Never discard a conflicting revision to force a match.

**How to supply the words independently**

- Without a transcript, macOS can use the [local Vision helper](../scripts/slide_ocr.swift) with Swift from Xcode or Command Line Tools. It only receives the rectified projection. It requests English and Traditional Chinese and can miss text. Review the result at full size.
- On any platform, read the close-up yourself or ask your assistant. Save one UTF-8 `*.transcript.json` file per close-up next to the photos, following the [example](../examples/sample-event/slide.transcript.json). Use just `photo_sha256` and `lines`, with at least two distinct complete lines from the photo. Never copy the document into the transcript. The hash binds the reviewed text to the photo even after a rename. If transcripts are present but none matches that photo, the tool stops the replacement for review.
- If you have no transcript yet, run once with `--no-ocr` to find a candidate. Check `reference_candidate.photo`, inspect the photo, and use the reported `photo_sha256` for that file. Save the independent transcription and rerun to a fresh output folder. If no candidate is found, use the reviewed plan below.
- PDFs, office documents and slides such as PPTX require inspection. Provide a permitted UTF-8 extract of the matching page in a dedicated working folder with the photos. Preserve the original files. The CLI never treats an unreadable file as agreement. Limit text to 1 MiB per file, 4 MiB total and 32 documents including transcripts.

**Reviewed plans.** For a longer agenda, select complete rows from the close-up and verify them against every relevant document before specifying the screen corners. The tool looks for those rows in order, so other sessions can appear in the same agenda.

Use the [demo plan](../examples/event-plan.json) as a template for `reference.text_check`.

- **`lines`** holds the complete lines you read from the photo, in order. Keep each time and title together, e.g. `10:00 Hands-on session`. The check ignores extra whitespace.
- **`document`** optionally identifies a preferred text file in the event folder. The same format and size rules apply. If it was renamed, a single remaining document can replace it only after the content matches. Multiple possible replacements require review. No supported text file can be bypassed by omitting `text_check` or naming a different one.
- **`photo_sha256`** ties the transcription to the reviewed file. Double-check the photo after any change before updating its hash. Run this from the project folder with the actual photo path.

```bash
.venv/bin/python -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('event-photos/closer.jpg').read_bytes()).hexdigest())"
```

Check `reference_documents`, `reference_transcript` (automatic mode), `text_verified` and `slide_restored`. A text match alone does not authorize a composite. The tool checks local and overall stroke patterns after alignment. `reference_rejected` preserves the projection and allows other corrections. In a document-free folder only, a reviewed plan without `text_check` may rely on image agreement alone and emits `reference_warning`. Review any warning manually. With `--crops`, the pick list also records these decisions.

### Restore a supplied slide export

Verify the page, wording and revision yourself before using `--slide`. The sibling-photo checks above do not run on a supplied export. Export the page as PNG and mark its position in the photo. The report records the slide filename and labels the output as an original slide composite.

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event/wide.jpg --output ./slide-output --keep-color --no-faces \
  --slide examples/workshop-agenda.png --slide-quad 42 36.1 63.3 36 63.8 61.5 41.8 61.8 --slide-strength 0.91
```

### Correct a corner-seat photo

The stage gets a partial perspective correction. [See the comparison](../assets/corner-seat-calculation.jpg) and [photo credit](../ASSET-LICENSES.md).

```bash
.venv/bin/python scripts/fix_photos.py examples/corner-seat.jpg --output ./corner-output --keep-color --no-faces \
  --perspective 57.6 44.0 89 36.6 89.6 48.6 57.9 52.8 --perspective-strength 0.5
```

## Correction controls

| Photo problem | What to try |
| --- | --- |
| Dark room or speaker | The default pass can brighten dark, front-facing faces. Check `faces_lightened` in the report. Use `--subject` for a missed speaker or `--shadow-lift` for the frame. `--no-faces`, `--subject` and `--preserve-face` disable automatic detection. |
| Speaker under red or colored stage light | `--subject` holds the lift below the brightest channel's limit and eases the cast slightly. Check `highlight_clipping` in the report and lower `--subject-strength` if a `highlight_warning` appears. |
| One person leans but the floor and screen are level | The camera is straight. Fix it with the crop. `rotation_reason` in the report explains why the photo was left unrotated. |
| Deliberate stage lighting | Use `--keep-color` to retain the stage colors. |
| Faint strokes, a color cast, or near-white highlights | Outline the screen with `--screen`. Use `--screen-text` for existing strokes, `--screen-white` with a known neutral patch, or `--screen-glare` for surviving highlight detail. |
| Tilted screen and a speaker near the edge | Mark the screen corners with `--perspective`, the speaker’s body with `--protect`, and the face with `--preserve-face`. |
| The same page is clearer in another file | Supply a verified sibling `reference` in the event plan or an exact `--slide` export. Preserve uncertain wording and label the composite. |
| Crops for a press release and social posts | Add `--crops`, with `--crop-focus` around the people to keep whole and `--crop-keep` around a sign to include when it fits. In an event plan use `crop_focus` and `crop_keep` per photo. |

Report a slide composite in the caption or pick list for documentary use.

The JSON report also explains each result:

| Field | Meaning |
| --- | --- |
| `rotation_reason` | Why the photo was or was not straightened, such as too few near-horizontal lines, lines that disagree, or a tilt already under 0.35°. |
| `highlight_clipping` | For each detected face, `--preserve-face` box, and `--subject` box: the share of pixels with a channel at its limit, before and after. |
| `highlight_warning` | Present when an edit added more than one point of clipping to a face or subject. |
| `subject_cast_eased` | How far chroma was pulled toward neutral inside `--subject`, from 0 to 0.12. Present only under clipped colored light. |
| `crops` | With `--crops`: each saved crop with its pixel box, delivered size, scale, whether `crop_keep` was included, and any warnings. |

With `--crops`, every corrected photo also gets four files in `crops/` and the output folder gets a `picklist.md`:

| File suffix | Shape and size | Use |
| --- | --- | --- |
| `_press_3x2` | 3:2, cropped pixels as they are | Press release, website |
| `_portrait_4x5` | 4:5, 1080×1350 | Instagram, Facebook, Threads, LinkedIn portrait post |
| `_square_1x1` | 1:1, 1080×1080 | Square post on any channel |
| `_link_1.91x1` | 1.91:1, 1200×628 | LinkedIn or Facebook landscape post, link preview |

Each crop keeps `crop_focus` whole with a small margin. `crop_keep` is included only while the people still fill at least half the frame. A crop that would need more than a 1.25× enlargement stays at its cropped size and carries a warning. Without `crop_focus` the crop is centered and the report says so.

## Tests and reporting

After setup, run the included tests from the project directory. On Windows use `.\.venv\Scripts\python.exe`.

```bash
.venv/bin/python -m unittest discover -s tests
```

If Node.js 18 or newer is available, run `node --test tests/browser.test.cjs` to check the editor without installing npm packages. The Python tests compare the published examples with fresh exports. They also check the browser plan against the Python tool when Node.js is available.

For an issue, include the system, Python version, the command used, and relevant lines from the JSON report. Remove personal paths and use a photo you have permission to share. For security issues, follow [SECURITY.md](../SECURITY.md).

---

## 繁體中文

[回繁體中文首頁](../README.zh-TW.md) · [English](#usage-guide)

- [在瀏覽器試用](#在瀏覽器試用)
- [平台相容與離線安裝](#平台相容與離線安裝)
- [AI 助手相容性](#ai-助手相容性)
- [命令列範例](#命令列範例)
- [修圖參數](#修圖參數)
- [測試與問題回報](#測試與問題回報)

### 在瀏覽器試用

[拖曳白線看投影文字](https://weimingli925.github.io/make-event-photos-postable/?lang=zh-TW)。畫面顯示的是 Python 實跑輸出的照片。把 **10:00** 改成 **10:30**，就能看到核對不符時保留的版本。想看透視校正，可切到[角落側拍範例](https://weimingli925.github.io/make-event-photos-postable/?lang=zh-TW#stage)。

1. 開啟[角度編輯器](https://weimingli925.github.io/make-event-photos-postable/straighten.html?lang=zh-TW)。直接操作範例，或開啟一張本機靜態 JPEG 或 PNG。選取的照片留在裝置上。
2. 從左上角開始，順時針把 **1 到 4** 移到同一片平面螢幕的四角。可以拖曳，也可以先點編號再點目的地。方向鍵每次微調 0.1 個百分點，按住 Shift 每次移動 1 個百分點。
3. 調整強度。若想保護一張臉，把 **A** 移到臉的左上方，**B** 移到右下方。程式會檢查方框四角和中心的方向縮放比例差，必要時降低強度，使這五點的最大值不超過 4%。請看一下成品中的臉、舞台和畫面邊緣。
4. 下載 JPEG 副本（長邊最多 2,560 像素），也可下載 `event-plan.json`，讓 Python 在原始解析度套用設定。離開頁面或切換語言前請先下載。

若要套用設定，請先[安裝 Python 環境](#平台相容與離線安裝)。建立 `event-photos/` 資料夾，放入**原圖副本**並保留原檔名，把設定檔放在專案根目錄。下列指令會處理輸入資料夾裡所有支援的照片。Windows 請用 `.\.venv\Scripts\python.exe`。

```bash
.venv/bin/python scripts/fix_photos.py event-photos --event-plan event-plan.json --output rescued
```

瀏覽器與 Python 的重取樣方式不同，發文前請檢查原尺寸成品。檔案大小限制與設定檔內容請看[網頁隱私說明](../SECURITY.md#繁體中文)。

### 平台相容與離線安裝

請用標準版 **CPython 3.11–3.14**。下表列的是固定版本套件的 wheel 適用範圍。示範已在 Apple Silicon 和 Linux x86-64 跑過。Windows 和 Intel Mac 已核對上游釋出的 wheel。

| 系統 | 固定版本的 wheel 適用範圍 |
| --- | --- |
| macOS | macOS 15 以上，Apple Silicon 和 Intel |
| Linux | glibc 2.27 以上，x86-64 和 ARM64 |
| Windows | x64、ARM64 和 x86，請搭配相同架構的 CPython |

macOS 14 和 Alpine Linux 缺少目前固定版本的 OpenCV wheel。請用有相容二進位套件的環境。 [OpenCV wheel](https://pypi.org/project/opencv-contrib-python-headless/5.1.0.95/#files) · [Pillow wheel](https://pypi.org/project/Pillow/13.0.0/#files)

**已經裝過舊版？** 請重跑 `python3 scripts/setup_env.py` 啟用自動臉部補光。安裝程式會先驗證新版套件，再從專案專用的 `.venv` 移除衝突的 OpenCV 套件。離線升級請先更新 wheel。

離線安裝時，先找一台**作業系統、處理器架構與 Python 次版本相同**且可連網的電腦。在那台電腦的專案資料夾跑第一行。把產生的 `wheels` 資料夾複製到離線電腦的專案後，再跑第二行。Windows 用 `py -3` 取代 `python3`。

```bash
python3 scripts/setup_env.py --download-wheels ./wheels
python3 scripts/setup_env.py --wheelhouse ./wheels
```

兩種安裝都會驗證同一份固定版本和雜湊。用一般帳號，在自己可以寫入的專案資料夾安裝即可。 [資安政策](../SECURITY.md)

<a name="其他-ai-助手"></a>

### AI 助手相容性

不同助手都可以直接讀同一份 [SKILL.md](../SKILL.md) 當作工作指引。助手讀活動資料、比對照片和投影文字，再準備修圖設定，實際修圖由內附的 Python 程式在本機執行。要自動配對同頁投影或套用你提供的設定，也可以[直接用命令列](#命令列範例)。本專案無須設定 AI API Key。

要用助手流程，工作階段得能讀取檔案、看圖片，並獲准執行 Python。依你使用的助手登入或設定服務。Gemini CLI 若詢問是否信任工作資料夾，先確認路徑是這次要用的專案，再允許它執行工具。

#### 安裝 Skill

[下載 ZIP 的方式](../README.zh-TW.md#交給-ai-助手)不需要 Node.js。若你已經在用 AI 助手，可在可信任的專案資料夾內操作。以下安裝方式需要 Node.js 22.20.0 以上版本、npm 和 Git。

```sh
npx skills@1.11.0 add WeiMingLi925/make-event-photos-postable --project --skill event-photo-rescue
```

此指令固定安裝程式的版本，從 GitHub 取得專案目前的內容。請確認安裝位置，並先讀過 [SKILL.md](../SKILL.md)。[安裝程式](https://github.com/vercel-labs/skills#telemetry)可能傳送使用統計和安全檢查請求。在執行前設定環境變數 `DISABLE_TELEMETRY=1` 可以同時關閉兩者。

請助手找到安裝後的 `event-photo-rescue` 資料夾，在該目錄內用支援的 Python 版本執行 `scripts/setup_env.py`。私人照片和成品另放在工作資料夾，先用範例試跑。安裝 Skill 後，能否讀圖和執行命令仍取決於助手本身的能力和權限。

#### 用你的助手開啟專案

| 助手 | 如何開始 |
| --- | --- |
| Gemini CLI | 在解壓後的專案資料夾開啟終端機，輸入 `gemini`。讓檔案工具讀取指定照片，並在詢問時核准 Python 指令。[快速開始與登入](https://geminicli.com/docs/get-started/) · [圖片支援](https://geminicli.com/docs/tools/file-system/) |
| 千問 Qwen Code | 在專案資料夾開啟終端機，輸入 `qwen`。使用已設定且支援看圖及呼叫工具的服務。[快速開始](https://qwenlm.github.io/qwen-code-docs/en/users/quickstart/) · [登入與連線方式](https://qwenlm.github.io/qwen-code-docs/en/users/configuration/auth/) · [圖片支援](https://qwenlm.github.io/qwen-code-docs/en/developers/tools/file-system/) |
| Claude Code | 在 Claude Code 桌面版開啟本機專案資料夾，或在專案目錄輸入 `claude`。[桌面版](https://code.claude.com/docs/en/desktop) · [命令列快速開始](https://code.claude.com/docs/en/quickstart) · [圖片支援](https://code.claude.com/docs/en/tools-reference) |
| Codex | 在桌面版選 **This computer** 開啟專案，或在專案目錄輸入 `codex`。[桌面工作環境](https://learn.chatgpt.com/docs/environments/modes) · [命令列](https://developers.openai.com/codex/cli) |

如果助手只能讀專案內的檔案，就在專案裡建立 `event-photos` 資料夾，把這次要用的照片、議程或簡報複製進去，並把資料夾位置告訴助手。請另用輸出資料夾，並確認助手要求讀取的檔案和執行的指令。安裝完成後，Python 修圖可以在本機執行。若助手使用雲端模型，它讀到的檔案可能會傳給該服務商。[資安與隱私](../SECURITY.md)

#### 先確認助手能跑

第一次用某個助手或雲端工作階段時，先用內附示範。這段提示詞可以交給任何一個上述助手。

```text
請先讀 SKILL.md。使用專案現有的 Python 環境和固定套件版本，
如果缺少套件，用 scripts/setup_env.py 安裝。
請用內建讀圖工具（例如 Read、read_file 或 view_image）開啟
examples/sample-event 裡的 wide.jpg 和 closer.jpg，告訴我近照上的標題。
執行 scripts/fix_photos.py 處理 examples/sample-event，
加上 --event-plan examples/event-plan.json --output demo-output。
用讀圖工具開啟 demo-output/wide.jpg，和原圖比對投影，再給我實際的 JPEG 和 JSON 報告。
如果圖片、Python 或套件沒辦法使用，請直接說卡在哪一步。
```

如果 `demo-output` 已存在，請換新的輸出路徑。確認遠景的報告有 `status: saved`、`slide_restored: true`，以及 `reference_photo: closer.jpg`。通過後，把自己的活動資料夾交給助手，再用 [README 的提示詞](../README.zh-TW.md#交給-ai-助手)。如果目前的聊天可以看檔案但無法執行 Python，可先請它選圖並整理修圖設定，再用[命令列流程](#命令列範例)套用設定。

<details>
<summary>網頁版與雲端檔案工具</summary>

雲端聊天需要能開 ZIP、用相容套件執行 Python，並提供可下載的成品。只上傳你打算提供給該服務的檔案，先用內附範例測試。Claude 網頁版請使用已開啟檔案建立和程式執行工具的工作階段。若想匯入 Skill，可看 [Claude 自訂 Skill 設定](https://support.claude.com/en/articles/12512180-use-skills-in-claude)。

在一次 ChatGPT「資料分析」實測中，對話能打開 ZIP。內建 Pillow 與專案鎖定版本不相容，離線安裝三個相符的 wheel 後才跑完示範。如果雲端工作階段缺少套件且可執行安裝，請依[離線安裝說明](#平台相容與離線安裝)準備相符的 wheel，讓助手先執行 `scripts/setup_env.py --wheelhouse WHEEL_DIRECTORY` 再跑示範。[ChatGPT 資料分析](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt)

</details>

### 命令列範例

在專案資料夾先完成[安裝](../README.zh-TW.md#快速開始)。Windows 請以 `.\.venv\Scripts\python.exe` 代替 `.venv/bin/python`，用反斜線換行的指令合併成一行。

#### 基礎批次修圖

把 `../event-photos` 換成存放 JPEG、PNG 或 WebP 原圖的資料夾，路徑有空格就加引號。

```bash
.venv/bin/python scripts/fix_photos.py ../event-photos --output ./rescued
```

請使用新的輸出資料夾。單一資料夾裡有 2–64 張可見的 JPEG、PNG 或 WebP 照片時，程式會比較螢幕外形、大小、清晰度及拉正後的投影細節，不需要預先指定檔名和座標。如果投影被切到、畫面太小或找到多張近照，可改用[人工確認的四角設定](#試跑同場照片互補)。超過上限請依場次分批。一次指定多個資料夾或單獨指定照片時，不會跨檔搜尋。

加上 `--no-auto-reference` 可略過搜尋。加上 `--no-ocr` 只關閉 macOS 讀字，仍能用已核對的轉錄檔。指定 `--event-plan` 時，整批依設定檔配對，只讓指定的照片使用參照。不同場次分開處理，成品另存新資料夾。

#### 試跑同場照片互補

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event --event-plan examples/event-plan.json --output ./demo-output
```

要用在自己的活動，可以複製[示範設定檔](../examples/event-plan.json)，填入照片的實際檔名，在兩張照片上各標出同一頁。座標是影像依 EXIF 轉正後的百分比，依序為左上、右上、右下、左下。設定檔未列出的照片會跑基礎修正。頁面吻合度不足時，程式會保留其他修正，並回報參照未採用。

#### 核對近照文字

**自動配對。** 把相關照片和同頁的文字放在同一層。程式依副檔名搜尋可見的 UTF-8 `.txt`、`.md`、`.csv`、`.tsv`，不限定檔名或副檔名大小寫。純文字與 Markdown 逐行比對，包含原有標記。CSV 和 TSV 的同列欄位用空格連接。每一份文件都要符合所有非空白行的內容與順序。只統一 Unicode 和空白，保留時間、標點與人名。另一份版本有衝突就不合成。不同場次請分開處理，遇到版本衝突請先查證。

**從照片獨立取得文字**

- 沒有轉錄檔時，macOS 可用 Xcode 或 Command Line Tools 提供的 Swift 執行[本機 Vision 讀字](../scripts/slide_ocr.swift)。只傳入拉正後的投影區域，指定英文和繁體中文。讀字可能有漏，請放大檢查。
- 任何平台都可以由你或助手直接讀近照。每張近照在同一個資料夾存一份 UTF-8 `*.transcript.json`，照[範例](../examples/sample-event/slide.transcript.json)只填 `photo_sha256` 與 `lines`，從近照逐行轉錄，至少兩行相異的完整文字。不要拿議程當轉錄。雜湊讓程式在照片改名後仍能找到同一份檔案。若已有轉錄檔卻沒有相符的雜湊，會停止該次合成並提示複查。
- 還沒轉錄時，可先加 `--no-ocr` 找候選照片。打開 `reference_candidate.photo` 確認畫面，採用報告列出的 `photo_sha256`。存好獨立轉錄後，換新的輸出資料夾再跑。找不到候選時改用下方人工設定。
- PDF、Office 文件及 PPTX 等簡報須先檢查，將獲准使用的相符頁面另存 UTF-8 文字副本，和照片放在專用工作資料夾，保留原始文件。讀不到文件時不會視為通過。每檔 1 MiB，總計 4 MiB，含轉錄最多 32 份。

**人工確認的設定。** 議程涵蓋整天時，可從近照抄錄完整文字行，逐份對照相關文件後指定四角。程式要求這些文字依序出現，同一份議程可以包含其他場次。

依照[示範設定檔](../examples/event-plan.json)填寫 `reference.text_check`。

- **`lines`** 依序填入從近照讀到的完整文字行。時間和標題放在同一行，例如 `10:00 Hands-on session`。比對會忽略多餘空白。
- **`document`** 可指定同一資料夾內優先核對的文字檔，格式與大小限制同上。原檔名失效時，只有一份候選且內容相符才會改用新檔名。多份候選需要複查。省略 `text_check` 或指定不同的檔名，都不能略過其他支援的文字檔。
- **`photo_sha256`** 確認文字對應的是看過的那個檔案。照片更動後，請重新核對內容再更新雜湊值。從專案資料夾執行以下指令，將路徑換成實際的近照。

```bash
.venv/bin/python -c "import hashlib, pathlib; print(hashlib.sha256(pathlib.Path('event-photos/closer.jpg').read_bytes()).hexdigest())"
```

請看 `reference_documents`、自動模式的 `reference_transcript`、`text_verified` 和 `slide_restored`。文字吻合之後還要檢查對齊畫面的整體和局部筆畫。看到 `reference_rejected` 表示保留原投影，其他修正可繼續。只有在沒有支援文件的資料夾中，人工設定未提供 `text_check` 時才可能只靠影像合成，並出現 `reference_warning`。請人工核對。加上 `--crops` 後，提醒也會寫進選圖清單。

#### 使用原始投影片匯出檔

使用 `--slide` 前，請自行確認頁面、文字和版本。直接提供的匯出檔不會套用上述同場近照檢查。將這一頁匯出成 PNG，標記它在照片裡的位置。報告會記錄匯出檔名，並標示成品為原始投影片合成。

```bash
.venv/bin/python scripts/fix_photos.py examples/sample-event/wide.jpg --output ./slide-output --keep-color --no-faces \
  --slide examples/workshop-agenda.png --slide-quad 42 36.1 63.3 36 63.8 61.5 41.8 61.8 --slide-strength 0.91
```

#### 校正角落側拍

這個範例會部分校正舞台透視。 [前後對照](../assets/corner-seat-calculation.jpg) · [照片來源](../ASSET-LICENSES.md)

```bash
.venv/bin/python scripts/fix_photos.py examples/corner-seat.jpg --output ./corner-output --keep-color --no-faces \
  --perspective 57.6 44.0 89 36.6 89.6 48.6 57.9 52.8 --perspective-strength 0.5
```

### 修圖參數

| 照片問題 | 使用方式 |
| --- | --- |
| 全場或講者太暗 | 預設會對偵測到的偏暗正臉補光，數量見報告的 `faces_lightened`。漏掉講者時用 `--subject` 指定區域，全圖偏暗則用 `--shadow-lift`。使用 `--no-faces`、`--subject` 或 `--preserve-face` 都會停用自動偵測。 |
| 講者在紅光或彩色舞台光下 | `--subject` 補光時不會超過最亮色版的上限，並略微減輕色偏。看報告的 `highlight_clipping`；出現 `highlight_warning` 就調低 `--subject-strength`。 |
| 人站歪，但地板和投影幕是平的 | 相機沒歪，用裁切處理。報告的 `rotation_reason` 會說明為什麼沒有旋轉。 |
| 要保留舞台燈色 | 用 `--keep-color` 保留舞台原本的色調。 |
| 字太淡、投影偏色或亮部接近白色 | 先用 `--screen` 圈出投影。用 `--screen-text` 加強原有筆畫、用 `--screen-white` 取已知中性色，或用 `--screen-glare` 拉開仍保留的亮部層次。 |
| 投影幕歪，講者又靠近邊緣 | 用 `--perspective` 標投影幕四角、`--protect` 標講者全身，再用 `--preserve-face` 限制臉部比例變化。 |
| 同一頁在其他檔案比較清楚 | 活動設定檔可填已確認的同場 `reference`，也可用 `--slide` 提供同頁匯出檔。辨識不清的字保留原狀，有合成的成品要標記來源。 |
| 要新聞稿和社群用的裁切 | 加 `--crops`，用 `--crop-focus` 框出要完整留在畫面裡的人，用 `--crop-keep` 框出放得下就帶到的看板或獎名。活動設定檔裡每張照片用 `crop_focus` 和 `crop_keep`。 |

用於紀錄或新聞稿時，請在圖說或選圖清單標明投影片合成。

JSON 報告也會說明每張照片的處理結果：

| 欄位 | 意義 |
| --- | --- |
| `rotation_reason` | 有沒有扶正及原因，例如接近水平的線太少、線條角度不一致，或傾斜不到 0.35°。 |
| `highlight_clipping` | 每張偵測到的臉、`--preserve-face` 臉框和 `--subject` 範圍，修前與修後有色版爆掉的像素比例。 |
| `highlight_warning` | 修圖讓臉或主角的過曝比例增加超過 1 個百分點時出現。 |
| `subject_cast_eased` | `--subject` 範圍內彩度往中性收的幅度，0 到 0.12。只有彩色光造成過曝時才出現。 |
| `crops` | 使用 `--crops` 時：每個裁切的像素範圍、輸出尺寸、縮放倍率、有沒有帶到 `crop_keep`，以及警告。 |

加上 `--crops` 後，每張修好的照片會在 `crops/` 多存四個檔，輸出資料夾也會有一份 `picklist.md`：

| 檔名後綴 | 比例與尺寸 | 用途 |
| --- | --- | --- |
| `_press_3x2` | 3:2，維持裁切後的像素 | 新聞稿、官網 |
| `_portrait_4x5` | 4:5，1080×1350 | Instagram、Facebook、Threads、LinkedIn 直式貼文 |
| `_square_1x1` | 1:1，1080×1080 | 各平台方形貼文 |
| `_link_1.91x1` | 1.91:1，1200×628 | LinkedIn、Facebook 橫式貼文與連結預覽 |

每個裁切都會完整保留 `crop_focus` 並留一點邊。`crop_keep` 只有在人物仍占畫面一半以上時才會帶進去。需要放大超過 1.25 倍的裁切會維持原本的像素並附上警告。沒給 `crop_focus` 時是置中裁切，報告會提醒。

### 測試與問題回報

安裝後，在專案目錄執行內附測試。Windows 請用 `.\.venv\Scripts\python.exe`。

```bash
.venv/bin/python -m unittest discover -s tests
```

若已安裝 Node.js 18 以上版本，執行 `node --test tests/browser.test.cjs` 即可測試網頁編輯器，無須安裝 npm 套件。Python 測試會重新輸出範例，與網頁展示的成品比對。若有 Node.js，還會將網頁產生的設定交給 Python 測試。

一般問題請附作業系統、Python 版本、執行指令及相關的 JSON 報告內容。先移除個人路徑，照片請用你有權分享的檔案。資安問題依 [SECURITY.md](../SECURITY.md) 回報。
