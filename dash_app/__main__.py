import sys


def main() -> int:
    if "--self-test" in sys.argv:
        from dash_app.selftest import main as start
    elif "--forget-keys" in sys.argv:
        from dash_app.core.keys import forget as start
    else:
        from dash_app.ui.shell import main as start
    return start()


if __name__ == "__main__":
    sys.exit(main())
