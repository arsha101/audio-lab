# Setup (Windows)

1. Install [Miniconda](https://docs.conda.io/en/latest/miniconda.html) if you don't have conda.
2. Double-click **`setup.bat`**. It:
   - creates a Python 3.11 env at `%USERPROFILE%\conda-envs\audiolab`
     (outside OneDrive, so OneDrive doesn't sync gigabytes of packages),
   - installs the app's packages,
   - copies `.env.example` to `.env`,
   - adds an **Audio Lab** shortcut to your Desktop and Start menu.
3. Open Audio Lab from that shortcut (or `run.bat`). The window starts minimized and
   your browser opens the app. Clicking the shortcut again just reopens the page.

Use a different env folder by setting `AUDIOLAB_ENV` before running the `.bat` files.

## Google Drive library (optional)
Start Google Drive for desktop, then put your "My Drive" path in `.env`:
`AUDIOLAB_DRIVE_PATH=G:\My Drive`. Until then sounds are saved in `local_library\`.
