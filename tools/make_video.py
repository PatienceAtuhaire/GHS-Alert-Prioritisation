"""Build docs/presentation/GHS_Demo_Video.mp4: pitch-deck slides plus live-app scenes, with a spoken voice-over.

Steps: write scenes -> synthesise speech with Windows' built-in voice (PowerShell) -> make one clip per scene with
ffmpeg -> join the clips. Needs: python-pptx output from build_deck.py, slide PNGs from export_slides.ps1,
screenshots from shoot.ps1, and imageio-ffmpeg.

Run:  python tools/make_video.py
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DEMO = HERE / "demo"
WORK = DEMO / "video"
WORK.mkdir(exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1920, 1080

narr = json.loads((DEMO / "narration.json").read_text(encoding="utf-8"))   # one text per slide, in order
slide = lambda n: DEMO / "slides" / f"slide{n:02d}.png"                     # noqa: E731

APP = [("setup", "Live application: first-time setup",
        "Now the live application. On the very first run the only screen is first-time setup, which creates the administrator. Setup then closes for good, so nobody can take over a running system."),
       ("accounts", "Live application: the administrator adds the team",
        "The administrator signs in and creates every other account, each with one role. With the Demo mode switch at the top right turned on, a single button adds sample accounts for every role."),
       ("signin", "Live application: staff sign in",
        "Staff sign in with their own account. Passwords are stored only as salted hashes, and an account locks for a few minutes after repeated wrong attempts. The public never needs an account."),
       ("home", "Live application: Home",
        "The home page shows the 7-1-7 target and one card per role, in the order a report travels, so each person can open their own screen."),
       ("report", "Live application: a community member reports a concern",
        "A community member describes the concern in plain words. If they type a phone number or an e-mail address, the system politely refuses, so no personal data is stored."),
       ("reportsent", "Live application: the rumour is received",
        "Here a community member shares a rumour: children with fever and a rash in a village in Gulu. One press of send, and they receive a reference number to track the report. From here the system takes over: the call desk sees it, and it travels on to the district, the laboratory and the regional centre."),
       ("calldesk", "Live application: the call desk inbox",
        "The call desk sees a short inbox, oldest case first. Opening a case shows what the community said, a progress strip, and a simple decision form."),
       ("case", "Live application: an open case",
        "Inside a case, the officer sees what the community said, the progress strip, the history so far, and a short decision form with plain word ratings."),
       ("command", "Live application: the command centre",
        "The command centre ranks every alert by urgency, with a watch list for urgent alerts that still need escalation."),
       ("timeliness", "Live application: 7-1-7 timeliness",
        "The seven one seven view shows how many alerts met each target, and names the biggest slowdown, so managers know where to improve first."),
       ("explain", "Live application: why this score?",
        "And for any alert, the score is explained factor by factor, so an expert can challenge it.")]


def font(size: int, bold: bool = False):
    """Load a Windows font with a fallback."""
    for name in ("segoeuib.ttf" if bold else "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def app_frame(name: str, caption: str) -> Path:
    """A 1080p frame: caption bar on top, the app screenshot fitted underneath."""
    frame = Image.new("RGB", (W, H), (9, 75, 79))
    d = ImageDraw.Draw(frame)
    d.rectangle((0, 0, W, 84), fill=(14, 107, 107))
    d.text((48, 18), caption, font=font(40, True), fill="white")
    shot = Image.open(DEMO / "crop" / f"{name}.png").convert("RGB")
    box_w, box_h = W - 160, H - 84 - 70
    scale = min(box_w / shot.width, box_h / shot.height)
    shot = shot.resize((int(shot.width * scale), int(shot.height * scale)), Image.LANCZOS)
    frame.paste(shot, ((W - shot.width) // 2, 84 + (H - 84 - shot.height) // 2))
    out = WORK / f"app_{name}.png"
    frame.save(out)
    return out


# order: title, problem, solution, live app scenes, then the rest of the deck (slides 4 and 5 repeat the app shots)
scenes = [(slide(1), narr[0]), (slide(2), narr[1]), (slide(3), narr[2])]
scenes += [(app_frame(n, cap), txt) for n, cap, txt in APP]
scenes += [(slide(i), narr[i - 1]) for i in (6, 7, 8, 9, 10)]

jobs = [{"wav": str(WORK / f"s{i:02d}.wav"), "text": t} for i, (_, t) in enumerate(scenes, 1)]
(WORK / "speech.json").write_text(json.dumps(jobs), encoding="utf-8")
subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "speak.ps1"), str(WORK / "speech.json")], check=True)

clips = []
for i, ((img, _), job) in enumerate(zip(scenes, jobs, strict=True), 1):
    clip = WORK / f"c{i:02d}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-i", str(img), "-i", job["wav"],
                    "-af", "apad=pad_dur=0.8", "-shortest", "-r", "25", "-vf", f"scale={W}:{H},format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(clip)], check=True)
    clips.append(clip)

listing = WORK / "clips.txt"
listing.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
final = HERE.parent / "docs" / "presentation" / "GHS_Demo_Video.mp4"
subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c:v", "copy",
                "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)], check=True)   # even, louder sound
print("saved", final, f"{final.stat().st_size / 1e6:.1f} MB", len(clips), "scenes")
