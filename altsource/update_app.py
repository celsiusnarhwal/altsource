import contextlib
import json
import os
import plistlib
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import boto3
import hachitool

from altsource.models import App, Release

altsource_file = Path("altsource.json")
altsource = json.loads(altsource_file.read_text())

app = App.model_validate_json(os.getenv("APP"))  # ty: ignore[invalid-argument-type]
release = Release.model_validate_json(os.getenv("RELEASE"))  # ty: ignore[invalid-argument-type]

with TemporaryDirectory() as tmpdir, contextlib.chdir(tmpdir):
    ZipFile(release.ipa_name).extractall()
    info_plist = plistlib.loads(
        next(Path.cwd().glob("Payload/*.app/Info.plist")).read_bytes()
    )

    match app.platform:
        case "ios":
            app_icon = BytesIO(
                next(
                    Path.cwd().glob(
                        f"Payload/*.app/{info_plist['CFBundleIcons']['CFBundlePrimaryIcon']['CFBundleIconFiles'][0]}@2x.png"
                    )
                ).read_bytes()
            )
        case "tvos":
            subprocess.run(
                [
                    "swift",
                    "icon.swift",
                    next(Path.cwd().glob("Payload/*.app")),
                    "tvos_icon.png",
                ]
            )

            app_icon = BytesIO(Path("tvos_icon.png").read_bytes())

app_entry: dict = next(
    a
    for a in altsource["apps"]
    if a["bundleIdentifier"] == info_plist["CFBundleIdentifier"]
)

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

hachitool.notice("Uploading app icon to altsource-icons.celsiusnarhwal.dev")
file_key = info_plist["CFBundleIdentifier"] + ".png"

s3 = boto3.client(
    "s3",
    endpoint_url=os.getenv("S3_ENDPOINT"),
    aws_access_key_id=os.getenv("S3_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY"),
)
s3.upload_fileobj(
    app_icon,
    os.getenv("S3_BUCKET"),
    file_key,
    ExtraArgs={"ContentType": "image/png"},
)

app_entry["iconURL"] = f"https://altsource-icons.celsiusnarhwal.dev/{file_key}"

hachitool.notice("Writing altsource.json")
altsource_file.write_text(json.dumps(altsource, indent=2))
