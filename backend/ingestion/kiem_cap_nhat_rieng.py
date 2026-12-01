"""Compatibility CLI shim for `ingestion.verify_incremental_update`."""

import sys

from ingestion.verify_incremental_update import main

if __name__ == "__main__":
    sys.exit(main())
