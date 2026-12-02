"""PyInstaller entry point with absolute imports and a non-GUI build smoke check."""

import sys
import zipfile

from wonderworks_launcher.config import REQUIRED_KIT_FILES
from wonderworks_launcher.gui import main
from wonderworks_launcher.installer import bundled_kit


def smoke_test() -> None:
    with zipfile.ZipFile(bundled_kit()) as bundle:
        missing = [name for name in REQUIRED_KIT_FILES if name not in bundle.namelist()]
        if missing:
            raise RuntimeError(f"Embedded starter kit is missing: {missing}")


if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        smoke_test()
    elif "--gui-smoke-test" in sys.argv:
        from wonderworks_launcher.gui import Wizard

        window = Wizard()
        window.update_idletasks()
        window.destroy()
    else:
        main()
