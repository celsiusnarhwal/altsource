import json
import os

import hachitool
import yaml
from pydantic import TypeAdapter

from altsource.models import App

ta = TypeAdapter(list[App])
apps = ta.validate_python(yaml.safe_load(open("apps.yml")))

if input_app := os.getenv("INPUT_APP"):
    if selected_app := next((a for a in apps if a.name == input_app), None):
        output_apps = [selected_app]
    else:
        hachitool.fail(f"No app named {input_app}")
else:
    output_apps = apps

hachitool.set_output("apps", json.dumps(ta.dump_json(output_apps)))  # type: ignore[unbound-local-variable]
