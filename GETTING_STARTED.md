# Getting started: run this project on another laptop

Follow these steps in order. They take about 10 minutes the first time (most of it is downloading Python packages).
You do not need to know any Python to run the project.

## Step 1. Install Python (once)

1. Go to <https://www.python.org/downloads/> and download **Python 3.10 or newer** (3.12 or 3.13 is fine).
2. Run the installer. **Tick "Add python.exe to PATH"** on the first screen, then choose **Install Now**.
3. Check it worked. Open **Command Prompt** or **PowerShell** and type:

   ```
   python --version
   ```

   You should see `Python 3.10` or higher. If Windows says Python was not found, run the installer again and tick the PATH box.

## Step 2. Get the project

**Option A: download a ZIP (no extra software)**
1. Open the repository page on GitHub: <https://github.com/PatienceAtuhaire/GHS-Alert-Prioritisation>
2. Click the green **Code** button, then **Download ZIP**.
3. Right-click the downloaded file, choose **Extract All...**, and extract it somewhere simple such as `C:\Projects`.

**Option B: use Git**
```
git clone https://github.com/PatienceAtuhaire/GHS-Alert-Prioritisation.git
```

Open the extracted folder. You should see `run.bat`, `README.md`, and folders named `ghs`, `dashboard` and `docs`.

## Step 3. Start the app

**Windows:** double-click **`run.bat`**.

- The first time it creates a private Python environment (a `.venv` folder) and installs what the app needs. This needs an Internet connection and takes a few minutes. Later starts take seconds.
- A black window opens. **Leave it open** while you use the app.
- If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. The file only starts the app.

**macOS or Linux** (or if `run.bat` does not work), open a terminal in the project folder and run:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run dashboard/app.py
```

**Windows PowerShell version of the same thing:**

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run dashboard/app.py
```

(If PowerShell refuses to run `Activate.ps1`, type `Set-ExecutionPolicy -Scope Process Bypass` first, then try again.)

## Step 4. Open it in the browser

Open **<http://localhost:8501>**. (The window normally opens it for you.)

## Step 5. First use: a 5-minute tour

1. **Create the administrator.** On the first run the only screen is *First-time setup*. Choose a username, your name and a password of at least 10 characters. Use a new password, not one from another service. There is no password reset, so keep it safe.
2. **Add the team.** You land on **Accounts**. Create one account per person, each with one role: call desk, district, laboratory, regional centre, command centre.
3. **Share a rumour as a community member.** Open **Public > Report a concern**, describe what is happening in plain words (no names or phone numbers) and send it. You get a reference number.
4. **Follow it through.** Sign out, then sign in as the call desk to check the report. Then sign in as the district, laboratory and regional-centre users to continue the same case.
5. **See the result.** Sign in as the command centre user to see the ranked alerts, the "Why this score?" explanation and the 7-1-7 timeliness view.

**Want ready-made data to explore?** Turn on the **Demo mode** switch at the top right. The administrator then gets an **Add sample accounts** button, and the work desks offer **Add 5 sample reports**. Turn the switch off for the real, empty system.

## Step 6. Stop the app

Click the black window and press **Ctrl + C** (or just close the window). Your data stays in `data\ghs.db`.

## Run the tests (optional)

```
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

You should see all tests pass (139 at the time of writing).

## Start again from scratch

Stop the app, delete the file `data\ghs.db`, and start it again. You will be asked to create the administrator again.

## If something goes wrong

| Problem | What to do |
|---|---|
| `python` is not recognised | Reinstall Python and tick **Add python.exe to PATH**. Close and reopen the window. |
| The installer step fails | Check the Internet connection. On a school or office network, ask whether PyPI (pypi.org) is blocked. |
| "Port 8501 is already in use" | Another copy is running. Close it, or use another port: `.venv\Scripts\python.exe -m streamlit run dashboard\app.py --server.port 8502`, then open `http://localhost:8502`. |
| The browser shows a blank page | Wait a few seconds and refresh. Make sure the black window is still open. |
| You forgot the administrator password | There is no reset. Delete `data\ghs.db` and set up again (this removes the saved accounts and reports). |
| Everything looks broken after an update | Delete the `.venv` folder and run `run.bat` again to rebuild it. |

## Where to read next

- `README.md`: what the project is, the folder layout and the quality checks.
- `learn/README.md`: a 30-minute beginner path through the five OOP ideas, with exercises.
- `docs/README.md`: the proposal, the 12-page report, the presentations and the videos.
