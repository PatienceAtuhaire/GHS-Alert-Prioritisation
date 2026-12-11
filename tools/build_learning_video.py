"""Build docs/presentation/GHS_Learning_Guide.mp4: a narrated, detailed learning video for students.

It teaches the project in order: the code map, the architecture, each OOP principle shown with the REAL code
(read from the repository at build time, so the video can never drift from the source), a live-app walkthrough,
how to run and test it, hands-on exercises and a short quiz. Voice: Windows' built-in text-to-speech (speak.ps1).

Needs the screenshots in tools/demo/crop (see shoot_cdp.py), imageio-ffmpeg and Pillow.
Run:  python tools/build_learning_video.py
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import textwrap
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
DEMO = TOOLS / "demo"
WORK = DEMO / "learn"
WORK.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1920, 1080

BRAND, DARK, TINT, INK, MUTED = (14, 107, 107), (9, 75, 79), (224, 242, 241), (22, 41, 43), (86, 107, 109)
CODE_BG, CODE_FG, CODE_HL = (15, 31, 34), (220, 232, 232), (28, 74, 76)
KW, STR, COM, NUM = (127, 209, 204), (246, 190, 110), (120, 150, 150), (180, 160, 240)
KEYWORDS = {"class", "def", "return", "if", "else", "elif", "for", "in", "not", "raise", "import", "from", "None", "True", "False",
            "self", "and", "or", "is", "with", "as", "isinstance", "frozen", "dataclass", "ABC", "abstractmethod", "property"}


def font(size: int, bold: bool = False, mono: bool = False):
    """Load a Windows font at a size (Consolas for code, Segoe UI for text), with a safe fallback."""
    names = ("consolab.ttf" if bold else "consola.ttf",) if mono else (("segoeuib.ttf" if bold else "segoeui.ttf"), "arial.ttf")
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


# ---------------------------------------------------------------- reading real code from the repository
def lines_of(rel: str, first: int, last: int) -> list[tuple[int, str]]:
    """Numbered source lines first..last of a repository file."""
    src = (ROOT / rel).read_text(encoding="utf-8").splitlines()
    return [(n, src[n - 1]) for n in range(first, last + 1)]


def node_lines(rel: str, name: str, with_doc: bool = True) -> list[tuple[int, str]]:
    """Numbered source lines of a function or class found by name (via the ast module)."""
    text = (ROOT / rel).read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.FunctionDef | ast.ClassDef) and node.name == name:
            start = node.decorator_list[0].lineno if node.decorator_list else node.lineno
            return lines_of(rel, start, node.end_lineno)
    raise LookupError(name)


def join(*parts: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Join excerpts, with a gap marker (number 0) between them."""
    out: list[tuple[int, str]] = []
    for i, p in enumerate(parts):
        if i:
            out.append((0, "    ..."))
        out += p
    return out


# ---------------------------------------------------------------- frames
def base(caption: str, step: str = "") -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """A blank slide with the teal caption bar and a chapter label on the right."""
    img = Image.new("RGB", (W, H), (245, 249, 249))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 84), fill=BRAND)
    d.text((48, 17), caption, font=font(40, True), fill="white")
    if step:
        d.text((W - 48, 24), step, font=font(30), fill=(200, 232, 230), anchor="ra")
    return img, d


def wrap(d: ImageDraw.ImageDraw, text: str, f, width: int) -> list[str]:
    """Split text into lines that fit a pixel width."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=f) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    return lines + [cur] if cur else lines


def bullets(d, x, y, w, items, size=30, gap=18, color=INK, dot=BRAND):
    """Draw a bulleted list and return the y position below it."""
    f = font(size)
    for item in items:
        lines = wrap(d, item, f, w - 40)
        d.ellipse((x, y + size * 0.42, x + 12, y + size * 0.42 + 12), fill=dot)
        for ln in lines:
            d.text((x + 30, y), ln, font=f, fill=color)
            y += int(size * 1.3)
        y += gap
    return y


def card(d, box, title="", fill="white", outline=(214, 228, 227)):
    """Draw a white rounded card with an optional title."""
    d.rounded_rectangle(box, radius=18, fill=fill, outline=outline, width=2)
    if title:
        d.text((box[0] + 28, box[1] + 18), title, font=font(32, True), fill=BRAND)


def paint_code_line(d, x, y, text, f):
    """Draw one line of Python with simple colours: comments, strings, keywords."""
    if "#" in text and not re.search(r"['\"].*#.*['\"]", text):
        text, comment = text.split("#", 1)
    else:
        comment = None
    pos = x
    for tok in re.findall(r"\"[^\"]*\"|'[^']*'|\w+|\s+|.", text):
        if tok[0] in "\"'":
            col = STR
        elif tok in KEYWORDS:
            col = KW
        elif tok.isdigit():
            col = NUM
        else:
            col = CODE_FG
        d.text((pos, y), tok, font=f, fill=col)
        pos += d.textlength(tok, font=f)
    if comment is not None:
        d.text((pos, y), "#" + comment, font=f, fill=COM)


def code_frame(name, caption, step, code, notes, highlight=(), file_label=""):
    """Code on the left (real source, highlighted lines), 'what to notice' on the right."""
    img, d = base(caption, step)
    d.rounded_rectangle((40, 110, 1230, 1040), radius=16, fill=CODE_BG)
    if file_label:
        d.text((70, 124), file_label, font=font(26, True, mono=True), fill=KW)
    f = font(24, mono=True)
    y = 172
    for num, text in code[:30]:
        if num in highlight:
            d.rectangle((52, y - 2, 1218, y + 30), fill=CODE_HL)
        d.text((62, y), f"{num:>3}" if num else "   ", font=f, fill=COM)
        line = text.rstrip().replace("\t", "    ")
        paint_code_line(d, 120, y, line if len(line) <= 80 else line[:79] + "…", f)
        y += 31
    card(d, (1260, 110, 1880, 1040), "What to notice")
    bullets(d, 1288, 175, 560, notes, 29, 20)
    out = WORK / f"{name}.png"
    img.save(out)
    return out


def text_frame(name, caption, step, heading, items, sub=""):
    """A slide with a heading and a bulleted list."""
    img, d = base(caption, step)
    d.text((80, 130), heading, font=font(54, True), fill=INK)
    if sub:
        d.text((80, 205), sub, font=font(30), fill=MUTED)
    bullets(d, 100, 290 if sub else 240, 1700, items, 36, 26)
    out = WORK / f"{name}.png"
    img.save(out)
    return out


def cards_frame(name, caption, step, heading, cards):
    """A slide with side-by-side cards."""
    img, d = base(caption, step)
    d.text((80, 125), heading, font=font(50, True), fill=INK)
    n = len(cards)
    gap, w = 28, (W - 160 - 28 * (n - 1)) // n
    for i, (title, body) in enumerate(cards):
        x = 80 + i * (w + gap)
        card(d, (x, 230, x + w, 900), title)
        f = font(28)
        y = 300
        for ln in wrap(d, body, f, w - 56):
            d.text((x + 28, y), ln, font=f, fill=INK)
            y += 40
    out = WORK / f"{name}.png"
    img.save(out)
    return out


def command_frame(name, caption, step, heading, commands, notes):
    """Command frame."""
    img, d = base(caption, step)
    d.text((80, 125), heading, font=font(50, True), fill=INK)
    d.rounded_rectangle((80, 215, 1060, 215 + 70 + 78 * len(commands)), radius=16, fill=CODE_BG)
    f = font(30, mono=True)
    y = 250
    for label, cmd in commands:
        d.text((110, y), label, font=font(24), fill=COM)
        d.text((110, y + 32), cmd, font=f, fill=KW)
        y += 78
    card(d, (1100, 215, 1840, 215 + 70 + 78 * len(commands)), "Why")
    bullets(d, 1128, 280, 680, notes, 28, 14)
    out = WORK / f"{name}.png"
    img.save(out)
    return out


def image_frame(name, caption, step, picture: Path, notes, title="Try it"):
    """A screenshot on the left and 'try it' notes on the right."""
    img, d = base(caption, step)
    shot = Image.open(picture).convert("RGB")
    box_w, box_h = 1180, 940
    scale = min(box_w / shot.width, box_h / shot.height)
    shot = shot.resize((int(shot.width * scale), int(shot.height * scale)), Image.LANCZOS)
    img.paste(shot, (40 + (box_w - shot.width) // 2, 110))
    card(d, (1260, 110, 1880, 1040), title)
    bullets(d, 1288, 175, 560, notes, 29, 20)
    out = WORK / f"{name}.png"
    img.save(out)
    return out


def title_frame(name, line1, line2, line3):
    """The dark opening slide."""
    img = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 50, H), fill=BRAND)
    d.text((150, 270), line1, font=font(34, True), fill=(127, 209, 204))
    d.text((150, 340), line2, font=font(84, True), fill="white")
    d.text((150, 560), line3, font=font(38), fill=(207, 231, 229))
    out = WORK / f"{name}.png"
    img.save(out)
    return out


CROP = DEMO / "crop"
ARCH = ROOT / "docs" / "report" / "fig" / "arch.png"
CLASSES = ROOT / "docs" / "report" / "fig" / "classes.png"
STEPS = "Chapter"

# ---------------------------------------------------------------- the lesson
scenes: list[tuple[Path, str]] = []


def add(frame: Path, narration: str) -> None:
    """Register one scene: a picture plus what the voice says over it."""
    scenes.append((frame, narration))


add(title_frame("s01", "LEARNING GUIDE  |  CSC8101 OOP WITH PYTHON", "How the GHS project is built", "Read the code, run the app, and learn the five OOP principles"),
    "Welcome. This is a learning guide to the Global Health Security Alert Prioritisation project. By the end you will know where everything lives, "
    "how the five object oriented principles are used in real code, how to run and test the system, and how to extend it yourself. "
    "Pause the video whenever you want to read the code on screen. Everything you see is taken from the actual project files.")

add(text_frame("s02", "Learning guide", "Overview", "What you will learn", [
    "1. The problem and the 7-1-7 target, in one minute",
    "2. The project map and the architecture, layer by layer",
    "3. Five OOP principles, each shown in real code",
    "4. The live app: administrator first, then every role",
    "5. Run it, test it, and extend it with two exercises",
    "6. A short quiz to check your understanding"]),
    "Here is the plan. First, the problem the software solves. Second, the project map and architecture. Third, the five object oriented principles, each shown in real code. "
    "Fourth, a tour of the running app, starting with the administrator. Fifth, how to run and test it, with two exercises. And last, a short quiz.")

add(text_frame("s03", "1. The problem", "Chapter 1", "The problem and the 7-1-7 target", [
    "Health teams get many signals: suspected cholera, unusual deaths, sick animals.",
    "Without a method, nobody can say why one alert is reviewed before another.",
    "7-1-7 is the yardstick: detect within 7 days, notify within 1 day, respond within 7 days.",
    "Our software scores every alert, explains the score, and shows which of the three steps was too slow."]),
    "Health teams receive many signals at once. Without a clear method, nobody can say why one alert is reviewed before another, and when a response is slow, nobody knows where the time was lost. "
    "The world health community uses the seven one seven target. Detect a threat within seven days. Notify within one day. Respond within seven days. "
    "Our software scores every alert, explains the score, and shows which of those three steps was too slow. Keep that goal in mind, because it shapes every design decision.")

add(text_frame("s04", "2. The project map", "Chapter 2", "Where everything lives", [
    "ghs/   the rules, with no screens: domain, scoring, prioritisation, repository, governance, accounts, cases",
    "dashboard/   the screens: app.py builds the menu, views/ has one file per screen, ui/ is the design kit",
    "tests/   139 automated tests that check the rules and every screen",
    "data/   the 12 synthetic alerts, plus the SQLite database created on first run",
    "docs/ report, proposal and figures   |   pitch/ decks and videos   |   tools/ scripts that rebuild them"]),
    "Open the project folder and you will see a few top level folders. The ghs package holds the rules, and it contains no screen code at all, which is why it can be tested on its own. "
    "The dashboard folder holds the screens. App dot py builds the menu, each file in views is one screen, and ui is the design kit. "
    "Tests holds one hundred and thirty five automated tests. Data holds the twelve synthetic alerts. Docs, pitch and tools hold the written work, the presentations, and the scripts that rebuild them. "
    "Start reading in ghs, then dashboard.")

add(image_frame("s05", "2. Architecture", "Chapter 2", ARCH, [
    "Four layers, each with one job.",
    "Presentation: Streamlit screens.",
    "Services: accounts, cases, permissions.",
    "Core: the scoring engine and 7-1-7.",
    "Domain and storage: the Alert, the workflow, the repositories.",
    "A layer talks only to the layer below it."], "Read it top down"),
    "This is the architecture. Read it from the top down. The presentation layer is the Streamlit screens. Below it, the services layer handles accounts, cases and permissions. "
    "Next is the prioritisation core, where the engine scores, classifies and ranks alerts, and checks seven one seven. At the bottom is the domain, with the Alert and the workflow, and the storage behind repositories. "
    "The rule that makes this easy to change is simple. A layer only talks to the layer below it, and it talks through an abstract contract, never through a concrete detail.")

add(text_frame("s06", "2. How a request flows", "Chapter 2", "Follow one report through the code", [
    "1. A community member sends the form  >  CaseService checks it, PrivacyGuard refuses phone numbers  >  a repository saves it",
    "2. Staff sign in  >  AuthService checks the password hash  >  the menu shows only their own screen",
    "3. A staff action such as DeskVerify is a command object  >  the workflow moves the case  >  the audit log records who did it",
    "4. In the command centre, live cases become Alerts  >  the engine scores them with the chosen strategy  >  the dashboard shows rank and explanation"]),
    "Now follow a single report. One: a community member sends the form. The case service validates it, the privacy guard refuses phone numbers, and a repository saves it. "
    "Two: staff sign in, the account service checks the password hash, and the menu shows only their own screen. "
    "Three: a staff action such as desk verify is a command object. The workflow moves the case to the next stage, and the audit log records who did it. "
    "Four: in the command centre, live cases are converted into alerts, the engine scores them with the chosen strategy, and the dashboard shows the rank and the explanation.")

# ---- Chapter 3: the five OOP principles, with real code
alert_code = join(node_lines("ghs/domain/alert.py", "Alert")[:3], lines_of("ghs/domain/alert.py", 79, 92))
add(code_frame("s07", "3. Encapsulation", "Chapter 3", alert_code, [
    "frozen=True: once created, an Alert cannot be changed.",
    "__post_init__ checks every value as the object is built.",
    "Bad input raises ValueError, so an invalid Alert can never exist.",
    "Everything downstream can trust an Alert without defensive checks."],
    highlight={50}, file_label="ghs/domain/alert.py"),
    "Principle one, encapsulation. The Alert is a frozen data class, so once it is created nothing can change it. "
    "And in post init, every value is checked as the object is built. A negative case count, a rating outside one to five, a blank district, each raises a clear value error. "
    "The result is a guarantee: an invalid alert can never exist. That means the scoring code, which comes later, needs no defensive checks at all. "
    "Encapsulation here means the object protects its own rules.")

add(code_frame("s08", "3. Abstraction", "Chapter 3", lines_of("ghs/scoring/base.py", 9, 30), [
    "An abstract base class (ABC) defines WHAT every scorer must do.",
    "@abstractmethod: score, name and describe have no body here.",
    "You cannot create an AlertScoringStrategy directly. Only a subclass that fills the gaps.",
    "explain() has a default, and subclasses override it for transparency."],
    highlight={9, 12, 16, 20}, file_label="ghs/scoring/base.py"),
    "Principle two, abstraction. This abstract base class defines what every scoring method must do, without saying how. "
    "The abstract method decorator marks score, name and describe as promises that every subclass must keep. You cannot create this class directly, only a subclass that fills the gaps. "
    "Explain has a default, and subclasses override it so a score can be explained factor by factor. "
    "The same idea appears three more times in the project: for alert repositories, case repositories, and case actions.")

weighted = node_lines("ghs/scoring/strategies.py", "WeightedRiskScorer")
i_score = next(i for i, n in enumerate(weighted) if "def score" in n[1])
i_name = next(i for i, n in enumerate(weighted) if "def name" in n[1])
inherit_code = join(weighted[:5], weighted[i_score:i_score + 9], weighted[i_name:i_name + 2])
add(code_frame("s09", "3. Inheritance", "Chapter 3", inherit_code, [
    "WeightedRiskScorer inherits from AlertScoringStrategy.",
    "UrgencyScorer and Timeliness717Scorer inherit from it too.",
    "Each class supplies only what is different: its own score().",
    "Case actions follow the same pattern: DeskVerify, Escalate, CloseCase and more all extend CaseAction."],
    highlight={weighted[0][0]}, file_label="ghs/scoring/strategies.py"),
    "Principle three, inheritance. The weighted risk scorer inherits from the abstract strategy. So do the urgency scorer and the seven one seven scorer. "
    "Each subclass writes only what is different, its own way of calculating a score, and inherits the shared contract. "
    "The case actions use the same pattern. Desk verify, escalate and close case all extend one base class, and each only says who may do it, from which stage, and where the case goes next.")

add(code_frame("s10", "3. Polymorphism", "Chapter 3", join(node_lines("ghs/prioritisation/engine.py", "set_strategy"), [
    (0, ""), (0, "# usage: the SAME engine, different behaviour"), (0, "engine.set_strategy(WeightedRiskScorer())"),
    (0, "engine.rank(alerts)   # ranking one"), (0, "engine.set_strategy(UrgencyScorer())"), (0, "engine.rank(alerts)   # ranking two")])[:14], [
    "The engine knows only the abstract AlertScoringStrategy.",
    "Any subclass can be passed in, and the engine just calls score().",
    "isinstance guards against the wrong type (TypeError).",
    "Switching strategy in the dashboard changes the ranking with no change to the engine."],
    file_label="ghs/prioritisation/engine.py"),
    "Principle four, polymorphism. The prioritisation engine only knows the abstract strategy. Pass it any subclass, and it calls score, and each subclass answers in its own way. "
    "Set strategy first checks that the object really is a scoring strategy, otherwise it raises a type error. "
    "In the dashboard, switching between weighted risk, urgency and risk plus seven one seven changes the whole ranking, and the engine itself does not change by a single line. "
    "One call, different behaviour. That is polymorphism.")

t717 = node_lines("ghs/scoring/strategies.py", "Timeliness717Scorer")
add(code_frame("s11", "3. Composition", "Chapter 3", [n for n in t717 if not n[1].strip().startswith(('"""', "Extension", "breached", "(wraps", "Demonstr"))][:26], [
    "Timeliness717Scorer HAS a base scorer (self._base) and a 7-1-7 evaluator.",
    "It reuses the base scorer's explanation and adds a penalty line.",
    "Five extra points for every missed 7-1-7 interval, capped at 100.",
    "Prefer composition to copying: new behaviour, no duplicated code."],
    highlight={102, 103, 104}, file_label="ghs/scoring/strategies.py"),
    "Principle five, composition. The seven one seven scorer does not copy the weighted scorer. It holds one. Look at the constructor: it keeps a base scorer and a seven one seven evaluator as parts. "
    "Its explain method asks the base scorer for its explanation, then adds one more line, five points for every missed interval. "
    "This is the rule of thumb: build behaviour by assembling parts, rather than duplicating code. The engine itself is also composed, it holds a scorer, a classifier, a timeliness evaluator and an audit log.")

add(code_frame("s12", "Design pattern: Command", "Chapter 3", join(lines_of("ghs/cases/actions.py", 17, 34), lines_of("ghs/cases/actions.py", 69, 74)), [
    "Each step a person can take is an object: a Command.",
    "Class attributes say who (roles), from where (from_stages) and to where (to_stage).",
    "available() answers: may this role do this to this case now?",
    "DeskVerify needs only five lines, because the base class does the checking."],
    highlight={25, 26, 27}, file_label="ghs/cases/actions.py"),
    "A design pattern worth knowing: the command pattern. Every step a person can take is an object. A case action says who may do it, from which stage, and which stage it leads to. "
    "The available method answers a simple question: may this role do this to this case right now? "
    "Because the base class does all the checking, a new step such as desk verify needs only a few lines. The screens never hard code roles. They ask the permission policy, which asks these objects.")

add(code_frame("s13", "Accounts: administrator first", "Chapter 3", join(node_lines("ghs/accounts/service.py", "create_first_admin"), node_lines("ghs/accounts/service.py", "create_account")), [
    "The very first account is always the administrator.",
    "Once any account exists, setup refuses to run again.",
    "Only an administrator can create other accounts.",
    "The rule lives in the service, not only on the screen, so the screen cannot bypass it."],
    highlight=set(), file_label="ghs/accounts/service.py"),
    "Now a security design you can read in a few lines. The very first account is always the administrator, created on a setup screen. "
    "Once any account exists, that setup refuses to run again, so nobody can take over a running system. "
    "After that, only an administrator can create other accounts. The important detail is that this rule lives in the service, not only on the screen. "
    "A screen can be skipped, a service rule cannot. Passwords are stored only as salted hashes, and an account locks for five minutes after five wrong attempts.")

# ---- Chapter 4: the live app
add(image_frame("s14", "4. Live app: first-time setup", "Chapter 4", CROP / "setup.png", [
    "On the very first run this is the only screen. There is no menu.",
    "Choose a username, a name, and a password of at least 10 characters, typed twice.",
    "Use your own password. Do not reuse one from another service.",
    "There is no password reset in this prototype, so keep it safe."]),
    "Now the live app. On the very first run, this is the only screen. There is no menu yet. You create the administrator by choosing a username, a name, and a password of at least ten characters, typed twice. "
    "Use your own password and do not reuse one from another service. There is no password reset in this prototype, so keep it safe.")

add(image_frame("s15", "4. Live app: the administrator adds the team", "Chapter 4", CROP / "accounts.png", [
    "After setup you land on Accounts. Step 2: add your team.",
    "One account per person, one role each: call desk, district, laboratory, regional centre, command centre.",
    "Demo mode switch (top right) on: Add sample accounts creates all five at once.",
    "The table lists every account and its role."]),
    "After setup you land on the accounts screen. Step two is adding your team. Create one account per person, each with one role. "
    "With the demo mode switch at the top right turned on, the add sample accounts button creates one account for every role in a single click, which is perfect for practising. Below, a table lists every account and its role.")

add(image_frame("s16", "4. Live app: the public report form", "Chapter 4", CROP / "report.png", [
    "No account needed. Anyone can report a concern.",
    "Try typing a phone number into the text box: the system refuses it.",
    "You get a reference number. Keep it to track the report later.",
    "Code to read: dashboard/views/community.py and ghs/cases/model.py (PrivacyGuard)."]),
    "Next, the public side. Anyone can report a concern, with no account. Try typing a phone number into the description. The system refuses it politely, so no personal data is ever stored. "
    "You receive a reference number to track the report later. If you want to read the code behind this screen, open dashboard views community dot py, and the privacy guard in ghs cases model dot py.")

add(image_frame("s16b", "4. Live app: a rumour is received", "Chapter 4", CROP / "reportsent.png", [
    "This is the heart of the open system: a community member shares a rumour.",
    "They get a reference number. No name or phone number is stored.",
    "From here the system does the work: call desk, district, laboratory, regional centre.",
    "Code to read: CaseService.submit in ghs/cases/service.py."]),
    "Here is the heart of the open system. A community member shares a rumour: children with a fever and a rash in a village. One press of send, and they receive a reference number. "
    "From here the system takes over. The call desk sees the report, and it travels on to the district, the laboratory and the regional centre. The code is the submit method in ghs cases service dot py.")

add(image_frame("s17", "4. Live app: the call desk", "Chapter 4", CROP / "calldesk.png", [
    "Sign in as the call desk. You see only your own screen.",
    "The inbox shows oldest case first. The number in the menu is how many wait for you.",
    "Open a case to see what the community said and a short decision form.",
    "Code to read: dashboard/views/workdesk.py and ghs/cases/actions.py."]),
    "Now sign in as the call desk. You see only your own screen. The inbox lists the oldest case first, and the number in the menu shows how many cases are waiting for you. "
    "Open a case to see what the community said and a short decision form. This screen is one of four work desks that share the same code in workdesk dot py.")

add(image_frame("s18", "4. Live app: inside a case", "Chapter 4", CROP / "case.png", [
    "The progress strip shows where the case is in the journey.",
    "Only actions allowed for your role and the case's stage appear.",
    "Every action is saved with the time and your account name.",
    "Try: verify a case as call desk, then sign in as the district user and continue the same case."]),
    "Inside a case, the progress strip shows where the case is in the journey. Only the actions allowed for your role and the case's stage appear, because the permission policy decides. "
    "Every action is saved with the time and your account name. A good exercise: verify a case as the call desk, then sign out, sign in as the district user, and continue the same case.")

add(image_frame("s19", "4. Live app: the command centre", "Chapter 4", CROP / "command.png", [
    "The analyst sees every alert, ranked by the chosen scoring strategy.",
    "Switch the strategy and watch the ranking change: that is polymorphism, live.",
    "Four tabs: overview, alert queue, 7-1-7 timeliness, why this score.",
    "Code to read: dashboard/views/command.py and ghs/prioritisation/engine.py."]),
    "The command centre is where the engine is visible. The analyst sees every alert ranked by the chosen strategy. Switch the strategy in the sidebar and watch the ranking change. That is polymorphism, live. "
    "There are four tabs: overview, alert queue, seven one seven timeliness, and why this score. The code lives in command dot py and in the engine.")

add(image_frame("s20", "4. Live app: 7-1-7 timeliness", "Chapter 4", CROP / "timeliness.png", [
    "Three gates: detect, notify, respond. Each shows the share of alerts that met it.",
    "The banner names the biggest bottleneck.",
    "Change the limits in the sidebar and the results update.",
    "Code to read: ghs/domain/timeliness.py."]),
    "The seven one seven tab shows three gates, detect, notify and respond, each with the share of alerts that met it. A banner names the biggest bottleneck, so a manager knows where to improve first. "
    "Change the limits in the sidebar and everything recalculates. The logic is in ghs domain timeliness dot py, and it is a good file to read next.")

add(image_frame("s21", "4. Live app: why this score?", "Chapter 4", CROP / "explain.png", [
    "Every score is explained factor by factor.",
    "This comes from explain(), the method we saw in the abstract class.",
    "An expert can challenge any number because every point has a reason.",
    "Try: compare the explanation under two different strategies."]),
    "And the why this score tab explains any alert, factor by factor. This comes straight from the explain method we saw in the abstract class. "
    "An expert can challenge any number, because every point has a reason. Try comparing the explanation under two different strategies.")

# ---- Chapter 5: run, test, extend
add(command_frame("s22", "5. Run and test", "Chapter 5", "Run it and check it", [
    ("install", "pip install -r requirements.txt"),
    ("run the app", "streamlit run dashboard/app.py"),
    ("run the tests", "pytest -q"),
    ("style and types", "ruff check ghs dashboard tests"),
    ("", "mypy")], [
    "The first run shows first-time setup. Create the administrator.",
    "Tests cover bad input, the workflow, permissions, privacy, passwords and every screen.",
    "139 tests pass with 97% coverage of the ghs package.",
    "Set GHS_DB to use a different database file."]),
    "To run it yourself, install the requirements, then run streamlit run dashboard slash app dot py. The first run shows first-time setup, so create the administrator. "
    "To check the quality, run pytest. One hundred and thirty five tests pass, covering bad input, the workflow, permissions, privacy, passwords, and every screen in a headless browser. "
    "Ruff checks style and mypy checks types. Set the G H S D B variable if you want to try a different database file.")

SOLUTION = ("class CaseVolumeScorer(AlertScoringStrategy):\n"
            "    def score(self, alert):\n"
            "        return min(100.0, alert.cases * 2.0)\n"
            "    def name(self):\n"
            "        return 'Case volume'\n"
            "    def describe(self):\n"
            "        return 'Ranks by the number of cases (2 points each, max 100).'")
ex_code = [(0, ln) for ln in ("# Exercise 1: a NEW scoring strategy in about 7 lines", "# add to ghs/scoring/strategies.py", "", *SOLUTION.splitlines(),
                              "", "# then try it:", "engine.set_strategy(CaseVolumeScorer())", "print(engine.rank(alerts).head())")]
add(code_frame("s23", "5. Exercise 1: add a strategy", "Chapter 5", ex_code, [
    "Subclass AlertScoringStrategy and fill in the three abstract methods.",
    "Pass it to engine.set_strategy(). The engine needs no change.",
    "Bonus: register it in ghs/scoring/__init__.py so the dashboard lists it.",
    "Check yourself: write a test in tests/test_core.py that the score stays within 0 to 100."],
    file_label="exercise_1.py"),
    "Exercise one. Add a brand new scoring strategy. Subclass the abstract strategy and fill in the three abstract methods. Here is a version that ranks by the number of cases. "
    "Pass it to set strategy and the ranking changes, and the engine needs no change at all. For a bonus, register it in the scoring package so the dashboard lists it, and write a test that the score stays between zero and one hundred.")

add(text_frame("s24", "5. More exercises", "Chapter 5", "Exercises 2, 3 and 4", [
    "2. Change a weight: edit DEFAULT_WEIGHTS in ghs/scoring/strategies.py. Which alert moves most?",
    "3. Trace an action: perform one step in the app, then read data/audit_log.jsonl. Who, when, which stage?",
    "4. Break a rule on purpose: type a phone number, or try a case action with the wrong role. Read the error message, then find the line that raised it.",
    "Stretch: add a new role, then list which files you had to touch. Fewer is better design."]),
    "Three more exercises. Two: change a weight in the defaults and see which alert moves the most. "
    "Three: perform one step in the app, then open the audit log file and read who did what, when, and which stage it moved to. "
    "Four: break a rule on purpose, by typing a phone number, or trying an action with the wrong role. Read the error message, then find the line of code that raised it. "
    "For a stretch goal, add a new role and list how many files you had to touch. Fewer files means better design.")

add(text_frame("s25", "6. Quiz", "Chapter 6", "Check your understanding", [
    "Q1. Why can an invalid Alert never exist?",
    "Q2. What does the abstractmethod decorator enforce?",
    "Q3. How does the engine support new scoring methods without changing?",
    "Q4. Where is the rule that only an administrator creates accounts, and why there?",
    "Q5. Is Timeliness717Scorer inheritance, composition, or both?"]),
    "Time for a short quiz. Pause after each question. Question one: why can an invalid alert never exist? "
    "Question two: what does the abstract method decorator enforce? Question three: how does the engine support new scoring methods without changing? "
    "Question four: where is the rule that only an administrator creates accounts, and why is it there? Question five: is the seven one seven scorer inheritance, composition, or both?")

add(text_frame("s26", "6. Quiz answers", "Chapter 6", "Answers", [
    "A1. Alert is frozen and validates every value in __post_init__, raising ValueError.",
    "A2. Subclasses must implement those methods before they can be created.",
    "A3. It depends only on the abstract AlertScoringStrategy, so any subclass works (polymorphism).",
    "A4. In AuthService, so no screen can bypass it. The rule is enforced where the data changes.",
    "A5. Both: it inherits the strategy contract AND holds a base scorer (composition)."]),
    "Answers. One: the alert is frozen and validates every value in post init. Two: subclasses must implement those methods before they can even be created. "
    "Three: the engine depends only on the abstract strategy, so any subclass works. That is polymorphism. "
    "Four: in the account service, so no screen can bypass it. The rule is enforced where the data changes. "
    "Five: both. It inherits the strategy contract, and it holds a base scorer, which is composition.")

add(text_frame("s27", "Reading order", "Wrap-up", "A good reading order", [
    "1. ghs/domain/alert.py   encapsulation",
    "2. ghs/scoring/base.py then strategies.py   abstraction, inheritance, composition",
    "3. ghs/prioritisation/engine.py   polymorphism",
    "4. ghs/cases/actions.py and service.py   command pattern and the facade",
    "5. ghs/accounts/service.py   administrator first, secure sign-in",
    "6. dashboard/app.py then views/   how screens call the rules",
    "7. tests/   how each promise is checked"], "Then try the exercises."),
    "To finish, here is a good reading order. Start with the alert, for encapsulation. Then the scoring base and strategies. Then the engine, for polymorphism. "
    "Then case actions and the case service. Then the account service. Then the dashboard app and its views. And last, the tests, to see how each promise is checked. "
    "Good luck, and remember: read a little, run it, change something small, and run the tests again. Thank you for watching.")


# ---------------------------------------------------------------- speech, clips, final video
import os  # noqa: E402

if os.environ.get("DRY"):          # DRY=1 only draws the frames (quick check of the layout)
    raise SystemExit(f"frames drawn: {len(scenes)}")
jobs = [{"wav": str(WORK / f"s{i:02d}.wav"), "text": t} for i, (_, t) in enumerate(scenes, 1)]
(WORK / "speech.json").write_text(json.dumps(jobs), encoding="utf-8")
subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS / "speak.ps1"), str(WORK / "speech.json")], check=True)

clips = []
for i, ((img, _), job) in enumerate(zip(scenes, jobs, strict=True), 1):
    clip = WORK / f"c{i:02d}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-i", str(img), "-i", job["wav"],
                    "-af", "apad=pad_dur=1.0", "-shortest", "-r", "25", "-vf", f"scale={W}:{H},format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(clip)],
                   check=True)
    clips.append(clip)

listing = WORK / "clips.txt"
listing.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
final = ROOT / "docs" / "presentation" / "GHS_Learning_Guide.mp4"
subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c:v", "copy",
                "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)], check=True)
print("saved", final, f"{final.stat().st_size / 1e6:.1f} MB", len(clips), "scenes")
