import json
import os
import plistlib
import subprocess
from io import BytesIO
from pathlib import Path

import hachitool

from altsource.models import App, Release

altsource_file = Path("altsource.json")
altsource = json.loads(altsource_file.read_text())

app = App.model_validate_json(os.getenv("APP"))  # ty: ignore[invalid-argument-type]
release = Release.model_validate_json(os.getenv("RELEASE"))  # ty: ignore[invalid-argument-type]

info_plist = plistlib.loads(
    next(Path.cwd().glob("Payload/*.app/Info.plist")).read_bytes()
)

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

icon_filename = info_plist["CFBundleIdentifier"] + ".png"

app_entry["iconURL"] = f"https://git.seika.computer/celsiusnarhwal/altsource/raw/branch/main/icons/{icon_filename}"

hachitool.notice("Writing altsource.json")
altsource_file.write_text(json.dumps(altsource, indent=2))
