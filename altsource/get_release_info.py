import argparse
import json
import os
import re
import subprocess
import sys

import hachitool
import semver

from altsource.models import App, Release

parser = argparse.ArgumentParser()
parser.add_argument("--app", required=True)
args = parser.parse_args(sys.argv)

app = App.model_validate(args.app)

release_info = json.loads(
    subprocess.check_output(
        ["gh", "release", "view", "--json", "assets,tagName,body"],
        text=True,
        env={**os.environ, "GH_REPO": app.repo_slug},
    )
)
assets = release_info["assets"]
ipa = next(a for a in assets if re.match(app.pattern, a["name"]))  # ty: ignore[no-matching-overload]

try:
    marketing_version = semver.Version.parse(release_info["tagName"].lstrip("v"))
except ValueError:
    marketing_version = None

release = Release(
    ipa_name=ipa["name"],
    ipa_url=ipa["url"],
    marketing_version=marketing_version,
    release_notes=release_info["body"],
)

hachitool.set_output("release", release.model_dump_json())
