import argparse
import os
import sys

import hachitool
import httpx2 as httpx

from altsource.models import App

parser = argparse.ArgumentParser()
parser.add_argument("--app", required=True)
args = parser.parse_args(sys.argv[1:])

app = App.model_validate(args.app)

client = httpx.Client(
    base_url="https://mirror.seika.computer/api",
    headers={"x-api-key": os.getenv("GITEA_MIRROR_API_KEY")},  # ty: ignore[invalid-argument-type]
)

repo_id = next(
    r["id"]
    for r in client.get("/github/repositories")
    .raise_for_status()
    .json()["repositories"]
    if r["fullName"] == app.repo_slug
)

hachitool.notice(f"Gitea Mirror repository ID: {repo_id}")
hachitool.notice("Beginning sync")

client.post("/job/sync-repo", json={"repositoryIds": [repo_id]}).raise_for_status()

hachitool.notice("Waiting for sync to complete")
while True:
    repo_status = next(
        r["status"]
        for r in client.get("/github/repositories")
        .raise_for_status()
        .json()["repositories"]
        if r["id"] == repo_id
    )

    if repo_status == "synced":
        exit()
    elif repo_status != "syncing":
        hachitool.fail(f"{app.repo_slug} failed to sync to Gitea Mirror")
