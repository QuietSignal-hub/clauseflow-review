"""Versioned prompt files (prompts/<name>_v<N>.txt).

Each file has a system part and a user part separated by a line "=== USER ===".
Placeholders use $name (string.Template), so JSON braces in the prompt are safe.
The version string is stored on every review, so results stay reproducible.
"""

from dataclasses import dataclass
from pathlib import Path
from string import Template

_SEPARATOR = "=== USER ==="


@dataclass
class Prompt:
    version: str
    system: str
    user_template: Template

    def render(self, **values) -> tuple[str, str]:
        return self.system, self.user_template.substitute(**values)


def load_prompt(prompts_dir: Path, name: str, version: int = 1) -> Prompt:
    path = prompts_dir / f"{name}_v{version}.txt"
    system, user = path.read_text().split(_SEPARATOR, 1)
    return Prompt(f"{name}_v{version}", system.strip(), Template(user.strip()))
