import contextlib
import json
import os
import plistlib
import re
import subprocess
from pathlib import Path

import hachitool
from PIL import Image

from altsource.models import App, Release

altsource_file = Path("altsource.json")
altsource = json.loads(altsource_file.read_text())

app = App.model_validate_json(os.getenv("APP"))  # ty: ignore[invalid-argument-type]
release = Release.model_validate_json(os.getenv("RELEASE"))  # ty: ignore[invalid-argument-type]

app_archive = next(Path(app.slug).glob("Payload/*.app"))
info_plist = plistlib.loads(app_archive.joinpath("Info.plist").read_bytes())

app_entry: dict = next(
    a
    for a in altsource["apps"]
    if a["bundleIdentifier"] == info_plist["CFBundleIdentifier"]
)

for key in ["localizedDescription", "screenshots"]:
    app_entry.pop(key, None)

latest_version = app_entry["versions"][0]

hachitool.notice(
    f"Building version entry for {app.repo_slug} {release.marketing_version or latest_version['version']}"
)

app_entry["versions"].clear()
app_entry["versions"].append(latest_version)

app_entry["versions"][0].update(
    {
        "buildVersion": info_plist["CFBundleVersion"],
        "marketingVersion": str(release.marketing_version)
        or app_entry["versions"][0]["version"],
        "localizedDescription": release.release_notes,
    }
)

with contextlib.chdir(app_archive):
    match app.platform:
        case "ios":
            primary_icon_name = info_plist["CFBundleIcons"]["CFBundlePrimaryIcon"][
                "CFBundleIconFiles"
            ][0]
        case "tvos":
            primary_icon_name = info_plist["CFBundleIcons"]["CFBundlePrimaryIcon"]

    subprocess.run(["acextract", "-i", "Assets.car", "-o", "assets"])

    hachitool.notice(f"Primary icon name: {primary_icon_name}")
    app_icon = max(
        (
            f.resolve()
            for f in Path("assets").glob(f"{primary_icon_name}*.png")
            if next(re.finditer(r"^[A-Za-z\s]+", f.name)) == primary_icon_name
        ),
        key=lambda f: Image.open(f).size,
    )

icon_filename = info_plist["CFBundleIdentifier"] + ".png"

icons_dir = Path("icons")
icons_dir.mkdir(parents=True, exist_ok=True)
icons_dir.joinpath(icon_filename).write_bytes(app_icon.read_bytes())

app_entry["iconURL"] = (
    f"https://git.seika.computer/celsiusnarhwal/altsource/raw/branch/main/icons/{icon_filename}"
)

hachitool.notice("Writing altsource.json")
altsource_file.write_text(json.dumps(altsource, indent=2))
