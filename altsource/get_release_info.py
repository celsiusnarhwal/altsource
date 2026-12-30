import json
import os
import re
import subprocess

import hachitool
import httpx2 as httpx
import semver
from pyforgejo import PyforgejoApi

from altsource.models import App, Release

app = App.model_validate_json(os.getenv("APP"))  # ty: ignore[invalid-argument-type]

if app.is_private:
    forgejo = PyforgejoApi(
        base_url="https://git.seika.computer/api/v1", api_key=os.getenv("FORGEJO_TOKEN")
    )
    release_info = forgejo.repository.repo_get_latest_release(
        app.repo_owner, app.repo_name
    )

    ipa = next(a for a in release_info.assets if re.match(app.pattern, a.name))  # ty: ignore[no-matching-overload]

    ipa_name = ipa.name
    ipa_url = ipa.browser_download_url
    tag_name = release_info.tag_name
    body = release_info.body

    altstore_json_url = next(
        a.browser_download_url for a in release_info.assets if a.name == "altstore.json"
    )
    altstore_json = httpx.get(altstore_json_url).raise_for_status().json()
else:
    release_info = json.loads(
        subprocess.check_output(
            ["gh", "release", "view", "--json", "assets,tagName,body"],
            text=True,
            env={**os.environ, "GH_REPO": app.repo_slug},
        )
    )
    assets = release_info["assets"]
    ipa = next(a for a in assets if re.match(app.pattern, a["name"]))  # ty: ignore[no-matching-overload]

    ipa_name = ipa["name"]
    ipa_url = ipa["url"]
    tag_name = release_info["tagName"]
    body = release_info["body"]

    altstore_json = None

try:
    marketing_version = semver.Version.parse(tag_name.lstrip("v"))
except ValueError:
    marketing_version = None

release = Release(
    ipa_name=ipa_name,
    ipa_url=ipa_url,
    marketing_version=marketing_version,
    release_notes=body,
    altstore_json=altstore_json,
)

hachitool.set_output("release", release.model_dump_json())
