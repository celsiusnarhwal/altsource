# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "httpx2>=2.13.1",
#     "pillow>=12.3.0",
#     "pendulum>=3.3.0",
# ]
# ///

import argparse
import copy
import json
import plistlib
import sys
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import httpx2 as httpx
import pendulum
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument("--ipa", required=True)
parser.add_argument("--app-store-bundle-id", required=True)
parser.add_argument("--marketing-version", default=None)
parser.add_argument("--description", default="")
args = parser.parse_args(sys.argv[1:])

altsource_file = Path("altsource.json")
altsource = json.loads(altsource_file.read_text())

itunes_metadata = (
    httpx.get(
        "https://itunes.apple.com/lookup",
        params={"bundleId": args.app_store_bundle_id},
    )
    .raise_for_status()
    .json()["results"][0]
)

ZipFile(Path(args.ipa)).extractall()

info_plist = plistlib.loads(next(Path("Payload").glob("*.app/Info.plist")).read_bytes())

app = next(
    app
    for app in altsource["apps"]
    if app["bundleIdentifier"] == info_plist["CFBundleIdentifier"]
)

version = app["versions"][0]

app_copy = copy.deepcopy(app)

app.update(
    {
        "localizedDescription": args.description,
        "iconURL": itunes_metadata["artworkUrl100"],
        "screenshots": defaultdict(list),
    }
)

app["versions"][0].update(
    {
        "buildVersion": info_plist["CFBundleVersion"],
        "marketingVersion": args.marketing_version or info_plist["CFBundleShortVersionString"],
    }
)

for device in ["iphone", "ipad"]:
    for screenshot_url in itunes_metadata.get(
        "ipadScreenshotUrls" if device == "ipad" else "screenshotUrls", []
    ):
        screenshot = Image.open(
            BytesIO(httpx.get(screenshot_url).raise_for_status().content)
        )

        app["screenshots"]["device"].append(
            {
                "imageURL": screenshot_url,
                "width": screenshot.width,
                "height": screenshot.height,
            }
        )

if app != app_copy and version["date"] == app_copy["versions"][0]["date"]:
    version["date"] = pendulum.now("utc").to_iso8601_string()

altsource_file.write_text(json.dumps(altsource, indent=2))
