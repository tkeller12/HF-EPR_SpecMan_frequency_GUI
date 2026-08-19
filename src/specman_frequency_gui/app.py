"""Application entry point."""

from .gui import FrequencyGUI


def main() -> None:
    app = FrequencyGUI()
    app.mainloop()

