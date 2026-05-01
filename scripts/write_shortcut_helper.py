from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RELEASE_DIR = PROJECT_ROOT / "release"
SCRIPT_PATH = RELEASE_DIR / "Create Desktop Shortcut.cmd"
LAUNCHER_PATH = RELEASE_DIR / "Launch The Red Pen.cmd"


def resolve_portable_exe() -> Path:
  candidates = sorted(path for path in RELEASE_DIR.glob("*.exe") if path.is_file())
  if not candidates:
    raise FileNotFoundError(f"No portable executable found in {RELEASE_DIR}")

  portable_candidates = [path for path in candidates if "portable" in path.name.lower()]
  return portable_candidates[0] if portable_candidates else candidates[0]


def main() -> None:
  portable_exe = resolve_portable_exe()
  launcher = f"""@echo off
setlocal
set "ELECTRON_RUN_AS_NODE="
start "" "%~dp0{portable_exe.name}"
endlocal
"""
  script = """@echo off
setlocal
set "TARGET=%~dp0Launch The Red Pen.cmd"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$desktop=[Environment]::GetFolderPath('Desktop'); $shortcutPath=Join-Path $desktop 'The Red Pen.lnk'; $shell=New-Object -ComObject WScript.Shell; $shortcut=$shell.CreateShortcut($shortcutPath); $shortcut.TargetPath='%ComSpec%'; $shortcut.Arguments='/c ""%TARGET%""'; $shortcut.WorkingDirectory='%~dp0'; $shortcut.IconLocation='%~dp0{portable_exe.name},0'; $shortcut.Save()"
echo Desktop shortcut created for The Red Pen.
endlocal
""".replace("{portable_exe.name}", portable_exe.name)
  LAUNCHER_PATH.write_text(launcher, encoding="utf-8", newline="\r\n")
  SCRIPT_PATH.write_text(script, encoding="utf-8", newline="\r\n")
  print(f"Saved {LAUNCHER_PATH}")
  print(f"Saved {SCRIPT_PATH}")


if __name__ == "__main__":
  main()
