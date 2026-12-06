# Make Event Photos Postable

[繁體中文](README.zh-TW.md) · [Usage guide](docs/usage.md) · [MIT License](LICENSE)

![Make Event Photos Postable. A nervous coworker hands over his event photos. The marketing lead points to a tilted projection and a dark speaker and says, “We can’t post this.” Below the comic, an actual run levels a screen from 4.9 to 0.3 degrees off level.](assets/readme-cover-proof.jpg)

> The guy with the iPhone said, “I got it.” The press release goes out in an hour.

An AI Skill for rescuing event photos. Give it the folder your team brought back. It reads the projected text, checks the agenda or slides you include, and looks for a better shot of the same page. Get a clearer speaker photo, a straighter screen, and a set of images for press and social.

[**Start with an AI assistant**](#use-with-an-ai-assistant) · [**Run the demo**](#quick-start) · [**See the examples**](#examples)

## See the rescue in 25 seconds

Recover slide text from a closer photo, straighten a corner shot, and limit facial distortion during perspective correction.

[![Animated previews of the marked slide title and the two perspective corrections. Click to watch the full demo on YouTube.](assets/readme-preview.gif)](https://youtu.be/w0cP7EA_e7A)

[**▶ Watch with sound on YouTube**](https://youtu.be/w0cP7EA_e7A) · English narration and captions · [Media credits](ASSET-LICENSES.md)

## Use with an AI assistant

Use **Gemini CLI**, **Qwen Code**, **Claude Code**, **Codex**, or another assistant that can read your project folder, inspect photos, and run Python. They all follow the same [SKILL.md](SKILL.md).

**Run it yourself with Python.** For batch corrections or a prepared edit plan, use the [command-line quick start](#quick-start). The photo tool runs locally after setup and requires no AI account or API key.

1. On GitHub, choose **Code → Download ZIP** and unzip the project.
2. Open the unzipped project in your assistant, or start its terminal session from that folder. Give it access to the event photos and any agenda or slides you want it to consult. See the [setup for each assistant](docs/usage.md#ai-assistant-compatibility).
3. Paste this into the chat.

```text
Read this project's SKILL.md and use it to fix the photos in my event folder.
Check the projected text against the other photos and any agenda or slides.
Run the bundled Python tool and keep my originals intact.
Give me one ZIP with a press lead, a room photo, and useful social crops.
Tell me which files you used to verify a page or restore slide pixels.
```

You can name the outlet, such as LinkedIn or Instagram. If you are trying a new assistant or using a web chat, [run the sample first](docs/usage.md#check-your-setup). You can also [run the demo directly in Python](#quick-start).

## How the folder informs each edit

| What you give it | How it helps |
| --- | --- |
| Event photos | Compare the speaker, light, screen angle, and visible wording across the set. |
| An agenda, notes, or slides | Check the session, wording, and page version. |
| A sharper frame or the exact slide export | Restore projected detail when the page matches. |

The assistant chooses the references. Python applies the perspective, exposure, and screen corrections, with a separate control for protecting the speaker’s face. The shortlist names the source of any slide composite.

## Examples

### A blurry slide, recovered from the photo next to it

![The blurry wide shot, a sharper photo of the same page, and the corrected wide shot with a brightness trace through the marked title](assets/same-event-calculation.jpg)

![The same 10:00 Hands-on session line highlighted in agenda.txt, the close-up photo, and the corrected wide photo](assets/same-event-folder-evidence.jpg)

The assistant uses the [agenda text](examples/sample-event/agenda.txt) to confirm the time and wording of **10:00 Hands-on session**. The bundled [event plan](examples/event-plan.json) points Python to `closer.jpg` for the photographed lettering. Python checks the image match, aligns the close-up to the projection, and writes the corrected `wide.jpg`. Brightness spread along the title grows from **8 to 47 levels**. The demo uses a real stage photo with a simulated projection. [Photo credit and terms](ASSET-LICENSES.md)

### Read the original lettering in a low-resolution lecture photo

![A low-resolution lecture photo with a marked line through the same original letters before and after local contrast, plus a brighter speaker detail](assets/low-resolution-text-calculation.jpg)

The input was a **1,043 × 1,025** crop from a photo collage. A screen-only contrast pass makes the faint, recorded strokes easier to read, while a separate shadow lift brightens the speaker. Average brightness in the outlined face patch goes from **48 to 75** on the same 0–255 scale. Brightness spread along the marked line goes from **38 to 62 levels**. This run uses the original lettering in the photo. [Photo credit and terms](ASSET-LICENSES.md)

### A corner-seat shot with a straighter stage

![Before and after of a conference stage with marked screen corners, measured tilt, and a matching foreground attendee](assets/corner-seat-calculation.jpg)

The screen’s top edge goes from **8.9° to 4.5° off level**. Across an equal 300-pixel width, the screen edge rises **47 pixels before and 23 after**. The matching jacket marks an attendee who stays in the composition. [Try the command](docs/usage.md#correct-a-corner-seat-photo) · [Photo credit and CC BY-SA 2.0 terms](ASSET-LICENSES.md)

### A level screen with the speaker still looking like themselves

![Before and after showing the corrected projection angle, a zoomed brightness trace through a marked stroke, matching eye, nose, and mouth guides, and a straighter stage edge below the speaker’s feet](assets/speaker-calculation.jpg)

On a **1,477 × 1,108** source, the projection goes from **4.9° to 0.3° off level**. The edge beneath the speaker’s feet goes from **3.1° to 1.2° off level**. At the marked stroke, the letter-to-background brightness gap grows from **64 to 86 levels**. The face crops use the same magnification and mark the matching eyes, nose, and mouth. Across five points in the face region, the largest measured stretch was **3.9%**. [Photo credit and terms](ASSET-LICENSES.md)

## Quick start

Try the demo from the project directory. Use standard **CPython 3.11–3.14** on a [compatible system](docs/usage.md#platform-and-offline-setup).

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

Open `demo-output/wide.jpg`. The terminal’s JSON report identifies `closer.jpg` as the reference and labels the result a same-event slide composite. Use a fresh output folder when you rerun. See the [usage guide](docs/usage.md#command-line-examples) to run your own batch, use an original slide, or tune a correction.

## Security and rights

After dependency setup, the Python tool edits photos offline. It writes separate sRGB copies and removes source EXIF, GPS, and XMP metadata. The project’s code and documentation are MIT-licensed by **WEI-MING LI**. The example images have their own credits and terms. [Security policy](SECURITY.md) · [License](LICENSE) · [Asset credits](ASSET-LICENSES.md)

For setup or image-processing issues, include your system, Python version, and the command or steps to reproduce. [Tests and reporting](docs/usage.md#tests-and-reporting)

If the project helped you get an event photo out the door, star it so you can find it before the next one.
