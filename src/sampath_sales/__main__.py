"""Allow ``python -m sampath_sales``."""

import sys

from sampath_sales.cli import main

if __name__ == "__main__":
    sys.exit(main())
