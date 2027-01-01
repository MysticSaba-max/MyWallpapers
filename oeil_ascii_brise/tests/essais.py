"""Rejoue les effets du fond dans Chrome sans fenêtre et sans son, en environ 10 secondes.

    python oeil_ascii_brise/tests/essais.py

Les planches d'images vont dans tests/images/ (ignoré par Git).
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

SCENES = ("casse", "vie", "claude", "direct", "son", "mesures")
CHROME = pathlib.Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    bench = (HERE / "banc.js").read_text(encoding="utf-8")
    scenes = (HERE / "scenes.js").read_text(encoding="utf-8")
    canvas = '<canvas id="c"></canvas>'
    assert page.count(canvas) == 1, "canvas introuvable dans index.html"
    images = HERE / "images"
    images.mkdir(exist_ok=True)
    print("programme claude_direct.py", flush=True)
    failed = subprocess.run([sys.executable, str(HERE / "essai_direct.py")], stdin=subprocess.DEVNULL).returncode != 0

    # Le dossier temporaire (pages et profils Chrome) est supprimé à la sortie, même en cas d'erreur.
    with tempfile.TemporaryDirectory(prefix="oeil_essais_", ignore_cleanup_errors=True) as tmp:
        tmp = pathlib.Path(tmp)
        shutil.copy2(ROOT / "ref_crimson_eye.jpg", tmp)
        jobs = {}
        for name in SCENES:
            html = page.replace(canvas, f"<script>{bench}</script>{canvas}", 1)
            html = html.replace("</body>", f"<script>{scenes}\nscene(SCENES.{name});</script></body>", 1)
            (tmp / f"{name}.html").write_text(html, encoding="utf-8")
            jobs[name] = subprocess.Popen(
                [
                    str(CHROME), "--headless=new", "--mute-audio", "--no-first-run", "--hide-scrollbars",
                    "--allow-file-access-from-files", "--force-device-scale-factor=1", "--window-size=2560,1440",
                    "--virtual-time-budget=6000", "--enable-logging=stderr", f"--user-data-dir={tmp / ('profil-' + name)}",
                    f"--screenshot={images / (name + '.png')}", (tmp / f"{name}.html").as_uri(),
                ],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
        for name, job in jobs.items():
            try:
                log = job.communicate(timeout=50)[1].decode("utf-8", "replace")
            except subprocess.TimeoutExpired:
                job.kill()
                log = job.communicate()[1].decode("utf-8", "replace")
            lines = re.findall(r'BANC (OK|ECHEC) \| (.*?) \| (.*?)", source', log)
            print(f"\n{name}")
            for status, label, detail in lines:
                if label != "fin":
                    print(f"  {status:5} {label}  {detail}")
            if not any(label == "fin" for _, label, _ in lines):
                print("  ECHEC la scène n'est pas allée au bout")
                failed = True
            failed |= any(status == "ECHEC" for status, _, _ in lines)
    print("\n" + ("ECHEC" if failed else "Tout est bon"))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
