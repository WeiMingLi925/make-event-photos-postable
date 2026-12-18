# Security and privacy

## What runs locally

After setup, photo processing runs offline. The setup command installs the pinned wheels in the project's `.venv` as your ordinary user. It uses PyPI by default and `--wheelhouse` for an offline install. Both modes require binary wheels and verify SHA-256 hashes against `requirements.txt`. See the [platform and offline setup](docs/usage.md#platform-and-offline-setup).

Give an AI assistant access to the project, the event's input folder, and the intended output location. A hosted assistant receives any files you attach under that service's data policy. In a shared workspace, use a private work folder for images and keep photo access within your organization's permissions.

The tool reads the files and folders you supply. It writes separate sRGB copies and omits source EXIF, GPS, XMP, and other application metadata. On macOS and Linux, new output folders and photo files use owner-only permissions (`0700` and `0600`, respectively). On Windows, check the output location's inherited access permissions. Faces, slide contents, and other visible identifying details remain part of the image. Review the images and any filenames or paths in the JSON report before sharing.

## Browser editor

The browser loads the page and public examples from GitHub Pages. Opening a photo gives the editor access to that file. The editor decodes it in the current tab and draws a new JPEG locally. It has no upload endpoint, analytics, or third-party scripts. The hosting provider still receives ordinary page requests.

The editor accepts one still JPEG or PNG up to 24 MiB and 32 megapixels. Each side must be at least 64 pixels, with an aspect ratio up to 6:1. The exported JPEG has a maximum long edge of 2,560 pixels. The optional `event-plan.json` contains the original filename and marked areas. Keep both downloads private until reviewed. Switching languages or reloading clears your edits.

## Input boundaries

- The tool allows still JPEG, PNG, and WebP images, and limits images to 64 MiB and 32 megapixels. Embedded ICC profiles are capped at 1 MiB.
- Folder input reads one level and skips symbolic links. Explicit image and plan paths cannot be symbolic links. The tool refuses an output folder that is the same as an input folder and opens each output exclusively to preserve existing files.
- Event plans are JSON, up to 1 MiB. Duplicate keys and unknown options are rejected. A photo can only reference a different original image in the supplied folder. Repeated region options accept up to 32 entries per type per photo.
- The supported setup uses the versions and SHA-256 wheel hashes in [requirements.txt](requirements.txt). The script requires Pillow 13.0.0 or later, which fixes a reported EXIF parsing issue. [Pillow advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-wqgw-9xfh-qf2g)

This is a local editing tool. If you integrate it into a service that accepts arbitrary uploads, decode images in an isolated worker with bounded memory, CPU and execution time. Keep your work directories private and use a separate output folder.

Use a dedicated working folder with only relevant inputs. Folder runs skip dotfiles and subdirectories. A single folder of 2–64 photos enables automatic projection matching by default. Use `--no-auto-reference` for an ordinary batch. Reviewed plans and automatic references both check visible UTF-8 TXT, Markdown, CSV and TSV documents in that folder, regardless of basename. A suspected credential file, a linked document, an unreadable or oversized file, or a recognized office document needing extraction blocks same-folder replacement. These safeguards cannot identify every private file. Never mix secrets into the event folder.

Allow up to 32 documents including `*.transcript.json`, each text file up to 1 MiB and 4 MiB combined. Automatic mode accepts a reviewed transcription bound to the close-up's SHA-256. A digest detects changed bytes but cannot authenticate an untrusted transcript. Only include trusted transcripts. On macOS with developer tools, absent a transcript, the program can invoke the bundled Swift helper through the system Swift executable. It passes a bounded projection PNG over stdin to local Vision. Use `--no-ocr` to disable this. Keep filenames, hashes, plans and transcripts private. The JSON report contains file references and status, without document bodies.

## Reporting

Use GitHub’s **Report a vulnerability** option if private reporting is enabled. Include the relevant command, tool and Python versions, and a short description. If the option is unavailable, ask the maintainer for a private contact in a public issue with a generic title. Keep source photos, secrets, and sensitive details out of public issues. [GitHub reporting instructions](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately)

## 繁體中文

網頁會從 GitHub Pages 載入靜態頁面和公開範例，主機仍會收到一般網頁請求。你開啟的照片只在目前分頁解碼，編輯器在裝置上輸出新的 JPEG，沒有照片上傳介面、分析追蹤或第三方腳本。

每次可開啟一張靜態 JPEG 或 PNG，檔案上限 24 MiB、3,200 萬像素，每邊至少 64 像素，長寬比最多 6:1。JPEG 成品長邊最多 2,560 像素。選用的 `event-plan.json` 包含原檔名和標記區域。分享前請檢查兩種下載檔。重新載入或切換語言會清除目前的編輯。

安裝完成後，修圖會在本機離線執行。安裝指令用一般使用者帳號把固定版本套件裝在專案的 `.venv`。預設從 PyPI 安裝，離線時用 `--wheelhouse`。兩種模式都只接受 wheel 二進位套件，並以 `requirements.txt` 中的 SHA-256 雜湊驗證。 [平台相容與離線安裝](docs/usage.md#平台相容與離線安裝)

給 AI 助手存取專案、同場活動的輸入資料夾和指定輸出位置即可。附到雲端對話的檔案會依該服務的資料政策處理。使用共用工作區時，照片放在私人資料夾，並依組織權限控管存取。

輸出是獨立的 sRGB 副本，會移除來源 EXIF、定位、XMP 和其他應用程式的中繼資料。在 macOS 和 Linux，新建的輸出資料夾和照片檔預設僅擁有者可存取，權限分別為 `0700` 和 `0600`。Windows 請檢查輸出位置繼承的存取權限。分享前請檢查畫面上的人臉、簡報及其他識別資訊，以及 JSON 報告中的檔名與路徑。

工具只接受靜態 JPEG、PNG、WebP，每張上限 64 MiB、3,200 萬像素，ICC 上限 1 MiB。資料夾只掃最上層並略過符號連結。JSON 設定檔上限 1 MiB，會拒絕重複鍵和未支援的欄位，參照必須是同資料夾的另一張原圖。每種可重複區域每張上限 32 個。輸出資料夾須分開，已存在的輸出檔會保留。

請只放入本場次獲准使用的資料。資料夾模式略過點號開頭的檔案及子目錄。單一資料夾有 2–64 張照片時，預設自動比對投影。加上 `--no-auto-reference` 可只做一般修圖。人工設定和自動配對都會核對同層可見的 UTF-8 TXT、Markdown、CSV、TSV 文件，不限定檔名。疑似含憑證的文件、連結、讀取失敗、檔案過大，以及需要先擷取文字的常見辦公室文件都會阻止同場投影合成。程式無法辨認所有私人檔案，請勿混入機密。

文件含 `*.transcript.json` 最多 32 份，每份文字檔上限 1 MiB、合計 4 MiB。自動模式使用以近照 SHA-256 綁定的轉錄。雜湊可偵測檔案變動，無法證明轉錄者可信，請只使用可信的轉錄。安裝開發工具的 Mac 沒有轉錄檔時，可透過系統 Swift 執行內附程式，僅透過標準輸入將限制大小的投影區 PNG 交給本機 Vision。加上 `--no-ocr` 可停用。JSON 報告只列檔案參照與狀態，不列文件內文。請妥善保管檔名、雜湊、設定與轉錄檔。

如果要在網站接收外部上傳，請把解碼放在有記憶體、CPU 和執行時間限制的隔離程序。若發現漏洞，請使用 GitHub 的私人通報功能。若未啟用，可在公開 Issue 單純詢問聯絡途徑。 [GitHub 私人通報說明](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately)
