"""Assemble the static site: the app page plus the latest call, history and quotes."""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main(out=os.path.join(ROOT, "site")):
    os.makedirs(out, exist_ok=True)
    shutil.copy(os.path.join(ROOT, "web", "index.html"), os.path.join(out, "index.html"))
    shutil.copy(os.path.join(ROOT, "web", "manifest.json"), os.path.join(out, "manifest.json"))
    shutil.copy(os.path.join(ROOT, "web", "icon.png"), os.path.join(out, "icon.png"))
    for name in ("today.json", "history.json"):
        src = os.path.join(HERE, "state", name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(out, name))
    if not os.path.exists(os.path.join(out, "live.json")):
        json.dump({"updated": None, "quotes": {}}, open(os.path.join(out, "live.json"), "w"))
    open(os.path.join(out, ".nojekyll"), "w").close()
    print("site ready:", sorted(os.listdir(out)))


if __name__ == "__main__":
    main(*sys.argv[1:])
