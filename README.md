# Make Event Photos Postable

[繁體中文](README.zh-TW.md) · [Usage guide](docs/usage.md) · [MIT License](LICENSE)

![Make Event Photos Postable. A nervous coworker hands over his event photos. The marketing lead points to a tilted projection and a dark speaker and says, “We can’t post this.”](assets/readme-cover.jpg)

> The guy with the iPhone said, “I got it.” The press release goes out in an hour.

An AI Skill for rescuing event photos. Give it the folder your team brought back. It reads the projected text, checks the agenda or slides you include, and looks for a better shot of the same page. Get a clearer speaker photo, a straighter screen, and a set of images for press and social.

[**Start with an AI assistant**](#use-with-an-ai-assistant) · [**Run the demo**](#quick-start) · [**See the examples**](#examples)

## See the rescue in 25 seconds

Recover slide text from a closer photo, straighten a corner shot, and limit facial distortion during perspective correction.

[![Animated before-and-after preview. Click to watch the full demo on YouTube.](assets/promo-preview.gif)](https://youtu.be/w0cP7EA_e7A)

[**▶ Watch with sound on YouTube**](https://youtu.be/w0cP7EA_e7A) · English narration and captions · [Media credits](ASSET-LICENSES.md)

## Use with an AI assistant

Choose an assistant that can open your project folder, inspect photos, and run Python. Each option uses the same [SKILL.md](SKILL.md) and bundled photo tool.

| Assistant | Model to start with |
| --- | --- |
| Gemini CLI | A Gemini Pro model with image input |
| Qwen Code | An image-capable Qwen model, such as Qwen3.6-Plus if available |
| Claude Code | Claude Sonnet |
| Codex | An image-capable GPT model available in your session |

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

### Test same-folder references with the bundled demo

![A blurry projection, a sharper photo of the same page, and the corrected wide shot](assets/same-event-demo.jpg)

*The wide shot gets its slide detail from a closer frame. The demo uses a real stage photo and a simulated projection. [Photo credit and terms](ASSET-LICENSES.md)*

In the [demo folder](examples/sample-event), the [agenda](examples/sample-event/agenda.txt) identifies the page. The sharper `closer.jpg` supplies the strokes reproduced in `wide.jpg`. The script checks the match and adjusts the source to the screen’s original light and color.

### From the corner seat · straighten the stage

![A conference hall viewed from the corner, before and after correcting stage perspective](assets/corner-seat.png)

*The stage lines are more level, and the rows of attendees stay in frame. Photo by Alex Micsik / AGERPRES FOTO, via the OSCE Parliamentary Assembly. [Source and CC BY-SA 2.0 terms](ASSET-LICENSES.md)*

### Onstage speaker · correct the screen and bring out the original lettering

![A speaker beside a projected slide before and after correction, with close-ups of the letters and face](assets/author-perspective.jpg)

*On the 1,477 × 1,108 source, the screen’s top edge goes from 4.9° to 0.3° off level. Local contrast brings out the recorded letters. Maximum sampled directional stretch in the marked face region is 3.9%. [Photo credit and terms](ASSET-LICENSES.md)*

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
