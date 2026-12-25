from __future__ import annotations

import importlib

from database import DB_PATH

MODULES = [
    "01_constraints",
    "02_rowid_autoinc",
    "03_foreign_keys",
    "04_alter_drop_rebuild",
    "05_temp_generated_ctas",
]


def main() -> None:
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        module.run()

    print(f"\nAll schema & constraint demos finished. Database saved at: {DB_PATH}")


if __name__ == "__main__":
    main()