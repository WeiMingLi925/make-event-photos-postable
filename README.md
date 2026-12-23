# Make Event Photos Postable

[![Python CI](https://github.com/WeiMingLi925/make-event-photos-postable/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/WeiMingLi925/make-event-photos-postable/actions/workflows/ci.yml)

[繁體中文](README.zh-TW.md) · [Download ZIP](https://github.com/WeiMingLi925/make-event-photos-postable/archive/refs/heads/main.zip) · [Usage guide](docs/usage.md) · [MIT + NO CLAUDE](LICENSE)

> The guy with the iPhone said, “I got it.” The press release goes out in an hour.

**The wide shot has the room. The close-up has the words. The agenda gives you a way to check.** Give the Python tool one event folder. It looks for a sharper photo of the same slide, checks the wording against the event files and restores the lettering only when the evidence agrees.

[**Try the before-and-after demo**](https://weimingli925.github.io/make-event-photos-postable/) · [**Straighten a photo in your browser**](https://weimingli925.github.io/make-event-photos-postable/straighten.html)

Straighten a tilted screen in your browser. Your photo stays on your device. For slide recovery and batch exports, run Python locally with or without an AI assistant. No API key required for the editor or Python tool.

[AI assistant](#use-with-an-ai-assistant) · [Python quick start](#quick-start) · [Examples](#examples) · [Watch on YouTube](#watch-the-project-introduction)

![Make Event Photos Postable comic. A coworker hands in an event photo with a tilted projection and a dark speaker. Below the comic, an actual run makes “Workshop agenda” readable again in the blurred wide shot by using a closer photo of the same simulated projection.](assets/readme-cover-proof.jpg)

## Use with an AI assistant

1. [Download and unzip the project](https://github.com/WeiMingLi925/make-event-photos-postable/archive/refs/heads/main.zip).
2. Open the project in an assistant that can **read local files, view photos, and run Python**. Put copies of the event photos in `event-photos/` inside the project, with any agenda or deck you want it to use. For HEIC photos, export a still JPEG first. [Assistant setup guide](docs/usage.md#ai-assistant-compatibility)
3. Paste this prompt.

```text
Read SKILL.md and rescue the photos in event-photos/.
Run folder matching first. Check every proposed pair against the photos,
agenda and any slides. If needed, transcribe the close-up independently.
Keep the original projection when sources disagree.
Run the bundled Python tool and save copies in a separate output folder.
Return one ZIP with a press lead, a room shot, useful social crops, and a
shortlist. Name any files used to verify wording or supply slide pixels.
Keep my originals intact and flag anything I should review before posting.
```

Name the outlet if you have one in mind, such as a press release, LinkedIn, Facebook, Instagram, Threads, or X. The assistant selects the strongest photos and prepares crops for the intended use. [See what you get](#what-you-get)

The [skill](SKILL.md) works with the tools your assistant provides. The [setup guide](docs/usage.md#ai-assistant-compatibility) covers Gemini CLI, Qwen Code, Claude Code and Codex. [Check your setup with public examples](docs/usage.md#check-your-setup) before sharing private files with a hosted assistant.

<details>
<summary>Already use an agent? Install the skill in your project</summary>

Use Node.js 22.20.0 or newer, npm and Git for this optional installer. Run it from a trusted project folder and review which agents it will configure. The ZIP works without Node.js.

```sh
npx skills@1.11.0 add WeiMingLi925/make-event-photos-postable --project --skill event-photo-rescue
```

Ask your assistant to use `event-photo-rescue` on your event folder. The skill includes the Python scripts. [Setup, privacy and installer options](docs/usage.md#install-the-skill)

</details>

## Why the whole folder helps

| File | What it contributes |
| --- | --- |
| The wide shot | The speaker, audience, and room you want to keep. |
| The agenda, notes, or deck | The title, wording, and page version to check against the photos. |
| A sharper shot of the same page or the exact slide export | The pixels used to recover missing projection detail. |

**Same layout, different time?** Rename `agenda.txt` to `Final schedule.TXT` and the tool still finds it. Change **10:00** to **10:30** and it keeps the original projection. Other corrections and crops still run.

### One folder, no hand-marked corners

1. Put copies of a wide shot, a closer photo and a matching agenda in one folder. The automatic pass looks for a single sharper match by comparing the visible screens. Filenames can change.
2. The tool reads a [reviewed transcript](examples/sample-event/slide.transcript.json) tied to the close-up’s SHA-256. Without one, a Mac with Swift developer tools can read the slide locally with Vision. On Windows and Linux, you or your assistant provide the transcript. **The agenda never supplies the letters or the transcript.**
3. The transcript and every supported document must agree line for line, ignoring blank lines. The program also checks the aligned strokes before blending. Conflicting versions, missing evidence or multiple candidate close-ups leave the projection alone.

Use one flat folder with 2–64 photos and UTF-8 `.txt`, `.md`, `.csv` or `.tsv` files for the same page. For a longer program, a PDF or a deck, see the [document and review workflow](docs/usage.md#check-reference-text). Check names and numbers before posting. Label any composite.

## What you get

Every run writes edited copies to a separate folder and prints a JSON report. Add `--crops` for the publishing set.

| Output | What it is |
| --- | --- |
| Corrected photos | One sRGB copy per input, with the same filename. Originals stay untouched. |
| `crops/` | Four fixed crops per photo: `_press_3x2` for a press release or website, `_portrait_4x5` (1080×1350) for Instagram, Facebook, Threads, and LinkedIn, `_square_1x1` (1080×1080), and `_link_1.91x1` (1200×628) for landscape posts and link previews. |
| `picklist.md` | Every delivered file with its intended use, size, composite status, and anything to check. |
| JSON report | What was done to each photo and why: slide restoration and its source, why a photo was or was not straightened, and highlight clipping on faces before and after. |

Mark the people who must stay whole with `crop_focus`, and a sign or award name with `crop_keep`. Each crop keeps the people whole, and includes the sign only while they still fill half the frame. The report warns when a crop had to drop the sign, is smaller than the delivery size, or was made without a marked region. [Crop rules and report fields](docs/usage.md#correction-controls)

![A corrected plenary hall photo with an orange crop_focus rectangle around the rostrum and screens, beside the four crops the script saved from it: press 3:2, portrait 4:5, square 1:1, and link 1.91:1.](assets/crop-set.jpg)

## Watch the project introduction

[![Silent excerpt from the introduction showing how a sharper photo of the same slide recovers blurry text in the wide shot. Click to watch with sound on YouTube.](assets/readme-preview.gif)](https://youtu.be/sBAJ6LQ2f8k)

[**▶ Watch the full introduction with sound on YouTube**](https://youtu.be/sBAJ6LQ2f8k) · [Preview credits](ASSET-LICENSES.md)

## Examples

<a name="test-same-folder-references-with-the-bundled-demo"></a>
<a name="a-blurry-slide-recovered-from-the-photo-next-to-it"></a>

### Recover a blurred slide from a closer shot

[Drag the divider](https://weimingli925.github.io/make-event-photos-postable/) to compare the results. Then change the agenda to **10:30** and see why the tool skips the replacement. The [bundled demo](examples/sample-event) uses a real venue photo with a fictional agenda, simulated blur and a sharper crop of the same projection.

![A blurred wide shot, a closer reference, and a corrected wide shot, with a brightness trace through the restored title.](assets/same-event-calculation.jpg)

Follow **10:00 Hands-on session** across three files. The [agenda](examples/sample-event/agenda.txt) confirms the time and wording, `closer.jpg` supplies the lettering, and the final `wide.jpg` puts it back on the projection. The [event plan](examples/event-plan.json) records the reference and screen corners.

![The same agenda line highlighted in the document, the closer photo, and the corrected wide photo.](assets/same-event-folder-evidence.jpg)

### Bring out text and a dark speaker in a small image

This **1,043 × 1,025** crop already had faint letter detail. Local contrast brings it out while a separate adjustment lifts the speaker’s shadows.

![Low-resolution lecture photo before and after, with separate measurements for the letter strokes and the speaker’s face patch.](assets/low-resolution-text-calculation.jpg)

### Straighten a stage shot from the corner seat

A partial perspective correction takes the screen’s top edge from **8.9° to 4.5° off level**. The matching jacket in the two foreground crops shows where the same attendee ends up after the correction. [Move the four corners yourself](https://weimingli925.github.io/make-event-photos-postable/straighten.html) · [Reproduce the edit](docs/usage.md#correct-a-corner-seat-photo) · [Photo credit and CC BY-SA 2.0 terms](ASSET-LICENSES.md)

![Corner-seat stage photo before and after, with marked screen edges and a matching attendee in the foreground.](assets/corner-seat-calculation.jpg)

### Level the screen and check what moved around the speaker

The main comparison tracks the projection edge, a marked letter stroke in the saved JPEG, and the stage edge beneath the speaker.

![Lecture photo before and after. The screen goes from 4.9° to 0.3° off level, the marked stroke’s brightness gap from 63.5 to 79.6 levels, and the stage edge from 3.1° to 1.2° off level.](assets/speaker-calculation.jpg)

The face check samples the four corners and center of the `--preserve-face` region. The last column compares the larger and smaller directional scales at each point. [Photo credit and terms](ASSET-LICENSES.md)

![Face close-ups with five numbered sample points, 1.7° clockwise rotation near the center, and a peak directional scale difference of 3.89%.](assets/speaker-face-directions.jpg)

## Quick start

Use **CPython 3.11–3.14** and run these commands from the unzipped project folder. [Check platform and setup requirements](docs/usage.md#platform-and-offline-setup).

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

Open `demo-output/wide.jpg`. Look for `reference_photo`, `reference_documents`, `text_verified: true` and `slide_restored: true` in the JSON report. The demo includes an independent [photo transcript](examples/sample-event/slide.transcript.json) so it works offline on every supported platform. It supplies no corner coordinates or photo pair.

**Try to break it.** Copy the sample folder, rename the agenda and change one time. Rerun with a fresh output directory. Look for `reference_rejected` and `slide_restored: false`. For your own photos, [start with a folder](docs/usage.md#basic-pass-on-an-event-folder). Use `--no-auto-reference` for ordinary edits without matching.

## Privacy, rights, and support

- **Local processing.** After dependency setup, Python runs offline without an AI account or API key. It preserves originals, writes separate sRGB copies, and strips source EXIF, GPS, and XMP metadata. A hosted assistant can send the files it reads to its service. [Security and privacy](SECURITY.md)
- **License.** The original code, Skill instructions and documentation are source-available under [MIT + NO CLAUDE (MITNC-1.0)](LICENSE). The license excludes Anthropic and its affiliates. Keep the notices and Section 2 restrictions when redistributing. [v0.2.0 remains under MIT](https://github.com/WeiMingLi925/make-event-photos-postable/blob/v0.2.0/LICENSE). [Separate media terms](ASSET-LICENSES.md)
- **Can I still use Claude Code?** Under Section 2(c), independent users can choose their own tools for their own non-Anthropic purposes. Using Claude Code gives Anthropic no right to retain this work or use it for training or evaluation. Check your service’s data settings before sharing files.
- **Support.** For a reproducible issue, include your OS, Python version, and command or steps. Keep private event photos out of public issues. [Tests and reporting](docs/usage.md#tests-and-reporting) · [GitHub Issues](https://github.com/WeiMingLi925/make-event-photos-postable/issues)

If this saved a photo you thought you couldn’t post, give the repo a star. You’ll have it handy for the next event.
