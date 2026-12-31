import os

import hachitool
import yaml
from pydantic import TypeAdapter

from altsource.models import App

ta = TypeAdapter(list[App])
apps = ta.validate_python(yaml.safe_load(open("apps.yml")))

if input_apps := os.getenv("INPUT_APPS"):
    if selected_app := next((a for a in apps if a.slug in input_apps.split(",")), None):
        output_apps = [selected_app]
    else:
        hachitool.fail(f"No app named {input_apps}")
else:
    output_apps = apps

hachitool.set_output("apps", ta.dump_json(output_apps).decode())  # type: ignore[unbound-local-variable]
