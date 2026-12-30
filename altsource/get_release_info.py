import json
import os
import re
import subprocess

import hachitool
import semver
from yarl import URL

from altsource.models import App, Release

app = App.model_validate_json(os.getenv("APP"))  # ty: ignore[invalid-argument-type]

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
    ipa_url=str(URL(ipa["url"]).with_host("git.seika.computer"))
    if app.is_private
    else ipa["url"],
    marketing_version=marketing_version,
    release_notes=release_info["body"],
)

hachitool.set_output("release", release.model_dump_json())
