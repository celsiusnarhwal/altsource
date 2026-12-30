import re
import typing as t

import semver
from pydantic import BaseModel, HttpUrl, computed_field
from pydantic_extra_types.semantic_version import SemanticVersion


class App(BaseModel):
    name: str
    repo: HttpUrl
    developer: str
    pattern: re.Pattern | None = None
    description: str | None = None
    category: t.Literal[
        "developer",
        "entertainment",
        "games",
        "lifestyle",
        "other",
        "photo-video",
        "social",
        "utilities",
    ]
    app_store_bundle_id: str | None = None

    @computed_field
    @property
    def repo_slug(self) -> str:
        return "/".join(self.repo.path.split("/")[1:3])  # ty: ignore[missing-union-attribute]

    @computed_field
    @property
    def repo_owner(self) -> str:
        return self.repo_slug.split("/")[0]

    @computed_field
    @property
    def repo_name(self) -> str:
        return self.repo_slug.split("/")[1]

    @computed_field
    @property
    def is_private(self) -> bool:
        return self.repo_owner == "celsiusnarhwal"


class Release(BaseModel):
    ipa_name: str
    ipa_url: HttpUrl
    marketing_version: SemanticVersion | None
    release_notes: str
