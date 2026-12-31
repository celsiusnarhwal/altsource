import os

import hachitool
import yaml
from pydantic import TypeAdapter

from altsource.models import App

ta = TypeAdapter(list[App])
apps = ta.validate_python(yaml.safe_load(open("apps.yml")))

if input_apps := os.getenv("INPUT_APPS"):
    selected_apps = [a for a in apps if a.enabled and a.slug in input_apps.split(",")]
else:
    selected_apps = apps

hachitool.set_output("apps", ta.dump_json(selected_apps).decode())  # type: ignore[unbound-local-variable]
