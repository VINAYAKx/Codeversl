"""Stable, quiet Python and command-line entry point."""

from app.companion import SyntheticLivingBrain, DefaultModeNetwork

if __name__ == "__main__":
    from app.cli import main

    raise SystemExit(main())
