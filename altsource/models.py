import re
import typing as t

from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    computed_field,
    field_serializer,
    model_validator,
)
from pydantic_extra_types.color import Color
from pydantic_extra_types.semantic_version import SemanticVersion


class App(BaseModel):
    name: str
    repo: HttpUrl
    slug: str
    include: list[str] = Field(default_factory=list)
    developer: str | None = None
    pattern: re.Pattern | None = None
    subtitle: str | None = None
    color: Color | None = None
    category: (
        t.Literal[
            "developer",
            "entertainment",
            "games",
            "lifestyle",
            "other",
            "photo-video",
            "social",
            "utilities",
        ]
        | None
    ) = None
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

    @classmethod
    @field_serializer("color")
    def serialize_color(cls, v: Color) -> str:
        return v.as_hex()

    @model_validator(mode="after")
    def validate_public_fields(self) -> t.Self:
        if not self.is_private:
            for field in ["developer", "pattern", "category", "subtitle", "color"]:
                if getattr(self, field) is None:
                    raise ValueError(f"Field {field} is required for public apps")

        return self


class Release(BaseModel):
    ipa_name: str
    ipa_url: HttpUrl
    marketing_version: SemanticVersion | None
    release_notes: str
    altstore_json: dict | None = None
