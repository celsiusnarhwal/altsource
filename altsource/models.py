import re
import typing as t

import pydantic
import pydantic.alias_generators
from pydantic import (
    AliasGenerator,
    BaseModel,
    ConfigDict,
    HttpUrl,
    computed_field,
    field_serializer,
    model_validator,
)
from pydantic_extra_types.color import Color
from pydantic_extra_types.semantic_version import SemanticVersion


class App(BaseModel):
    model_config = ConfigDict(
        alias_generator=AliasGenerator(
            validation_alias=pydantic.alias_generators.to_snake
        )
    )

    name: str
    repo: HttpUrl
    developer: str | None = None
    pattern: re.Pattern | None = None
    description: str | None = None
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
            for field in ["developer", "pattern", "category", "description", "color"]:
                if getattr(self, field) is None:
                    raise ValueError(f"Field {field} is required for public apps")

        return self


class Release(BaseModel):
    ipa_name: str
    ipa_url: HttpUrl
    marketing_version: SemanticVersion | None
    release_notes: str
