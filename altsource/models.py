import os
import re
import typing as t

from pydantic import (
    BaseModel,
    HttpUrl,
    computed_field,
    field_serializer,
)
from pydantic_extra_types.color import Color
from pydantic_extra_types.semantic_version import SemanticVersion


class App(BaseModel):
    name: str
    repo: HttpUrl
    slug: str
    developer: str
    pattern: re.Pattern
    subtitle: str
    color: Color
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
    platform: t.Literal["ios", "tvos"]
    enabled: bool = True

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

    @classmethod
    @field_serializer("color")
    def serialize_color(cls, v: Color) -> str:
        return v.as_hex()

    @classmethod
    def get(cls) -> t.Self:
        if serialized := os.getenv("APP"):
            return cls.model_validate_json(serialized)

        raise Exception("Environment variable APP is not set")


class Release(BaseModel):
    ipa_name: str
    ipa_url: HttpUrl
    marketing_version: SemanticVersion | None
    release_notes: str

    @classmethod
    def get(cls) -> t.Self:
        if serialized := os.getenv("RELEASE"):
            return cls.model_validate_json(serialized)

        raise Exception("Environment variable RELEASE is not set")
