from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from oil_movement_app.db import configure_session_factory, create_db_engine
from oil_movement_app.ui.main_window import MainWindow


def main() -> int:
    engine = create_db_engine()
    configure_session_factory(engine)

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
