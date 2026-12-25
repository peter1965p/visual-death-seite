"""Visual Death Seite: visual-death-seite [PROJEKTORDNER] [--version]"""
import sys


def main() -> int:
    if any(a in ("-V", "--version") for a in sys.argv[1:]):
        from . import VERSION
        print(VERSION)
        return 0
    from .oberflaeche import main as start
    return start(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
