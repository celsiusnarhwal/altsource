import argparse
import json
import plistlib
import sys
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import boto3
import httpx2 as httpx
import os
from PIL import Image
import mimetypes

parser = argparse.ArgumentParser()
parser.add_argument("--ipa", required=True)
parser.add_argument("--app-store-bundle-id", required=True)
parser.add_argument("--marketing-version", default=None)
parser.add_argument("--description", default="")
args = parser.parse_args(sys.argv[1:])

altsource_file = Path("altsource.json")
altsource = json.loads(altsource_file.read_text())

# itunes_metadata = (
#     httpx.get(
#         "https://itunes.apple.com/lookup",
#         params={"bundleId": args.app_store_bundle_id},
#     )
#     .raise_for_status()
#     .json()["results"][0]
# )

ZipFile(Path(args.ipa)).extractall()

info_plist = plistlib.loads(next(Path("Payload").glob("*.app/Info.plist")).read_bytes())

app = next(
    app
    for app in altsource["apps"]
    if app["bundleIdentifier"] == info_plist["CFBundleIdentifier"]
)

latest_version = app["versions"][0]
app["versions"].clear()
app["versions"].append(latest_version)

app_icon = next(Path("Payload").glob("*.app/AppIcon60x60@2x.png"))

s3 = boto3.client(
    "s3",
    endpoint_url=os.getenv("BUCKET_ENDPOINT_URL"),
    aws_access_key_id=os.getenv("BUCKET_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("BUCKET_SECRET_ACCESS_KEY"),
)

s3.upload_file(app_icon.resolve(), os.getenv("BUCKET_NAME"), app["bundleIdentifier"] + app_icon.suffix, ExtraArtgs={"ContentType": mimetypes.guess_type(app_icon)[0]})

app.update(
    {
        "localizedDescription": args.description,
        "iconURL": f"https://altsource-icons.celsiusnarhwal.dev/{app["bundleIdentifier"]}.png",
        # "screenshots": defaultdict(list),
    }
)

app["versions"][0].update(
    {
        "buildVersion": info_plist["CFBundleVersion"],
        "marketingVersion": args.marketing_version
        or info_plist["CFBundleShortVersionString"],
    }
)

# for device in ["iphone", "ipad"]:
#     for screenshot_url in itunes_metadata.get(
#         "ipadScreenshotUrls" if device == "ipad" else "screenshotUrls", []
#     ):
#         screenshot = Image.open(
#             BytesIO(httpx.get(screenshot_url).raise_for_status().content)
#         )

#         app["screenshots"]["device"].append(
#             {
#                 "imageURL": screenshot_url,
#                 "width": screenshot.width,
#                 "height": screenshot.height,
#             }
#         )

altsource_file.write_text(json.dumps(altsource, indent=2))
