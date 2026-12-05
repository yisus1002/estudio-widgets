import os
import sys
from pathlib import Path


def _arreglar_tcl():
    """Python 3.13.0 en un entorno virtual no encuentra Tcl/Tk: le indicamos dónde está."""
    base = Path(sys.base_prefix) / "tcl"
    for var, carpeta in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
        if var not in os.environ and (base / carpeta / "init.tcl" if var == "TCL_LIBRARY" else base / carpeta).exists():
            os.environ[var] = str(base / carpeta)


_arreglar_tcl()

from estudio.app import main  # noqa: E402

if __name__ == "__main__":
    main()
