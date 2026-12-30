import fnmatch
import json
import os
import plistlib
import subprocess
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import boto3
import hachitool
import httpx2 as httpx
from deepmerge import always_merger

from altsource.models import App, Release

altsource_file = Path("altsource.json")
altsource = json.loads(altsource_file.read_text())

app = App.model_validate_json(os.getenv("APP"))  # ty: ignore[invalid-argument-type]
release = Release.model_validate_json(os.getenv("RELEASE"))  # ty: ignore[invalid-argument-type]

with ZipFile(release.ipa_name) as archive:
    info_plist = plistlib.loads(
        archive.read(fnmatch.filter(archive.namelist(), "Payload/*.app/Info.plist")[0])
    )

if app.is_private:
    hachitool.notice(f"Getting altstore.json file for {app.repo_slug}")

    release_assets = json.loads(
        subprocess.check_output(
            ["gh", "release", "view", "--json", "assets"],
            text=True,
            env={**os.environ, "GH_REPO": app.repo_slug},
        )
    )
    altstore_json_url = next(
        a["apiUrl"] for a in release_assets if a["name"] == "altstore.json"
    )
    altstore_json = json.loads(
        httpx.get(
            altstore_json_url,
            headers={"Authorization": f"Bearer {os.getenv('GH_TOKEN')}"},
        )
        .raise_for_status()
        .text
    )

    altsource = always_merger.merge(altsource, altstore_json)

app_entry: dict = next(
    a
    for a in altsource["apps"]
    if a["bundleIdentifier"] == info_plist["CFBundleIdentifier"]
)

if not app.is_private:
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

if app.app_store_bundle_id:
    hachitool.notice("Looking up app icon via the iTunes API")

    itunes_metadata = (
        httpx.get(
            url="https://itunes.apple.com/lookup",
            params={"bundleId": app.app_store_bundle_id},
        )
        .raise_for_status()
        .json()["results"][0]
    )

    icon_url = itunes_metadata["artworkUrl100"]
else:
    hachitool.notice("Uploading app icon to altsource-icons.celsiusnarhwal.dev")
    file_key = info_plist["CFBundleIdentifier"] + ".png"

    with ZipFile(release.ipa_name) as archive:
        app_icon = BytesIO(
            archive.read(
                fnmatch.filter(archive.namelist(), "Payload/*.app/AppIcon60x60@2x.png")[
                    0
                ]
            )
        )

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

    icon_url = f"https://altsource-icons.celsiusnarhwal.dev/{file_key}"


app_entry["iconURL"] = icon_url

hachitool.notice("Writing altsource.json")
altsource_file.write_text(json.dumps(altsource, indent=2))
