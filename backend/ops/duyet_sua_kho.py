"""Compatibility CLI shim for `ops.approve_corpus_edit`."""

import sys

from ops.approve_corpus_edit import main

if __name__ == "__main__":
    sys.exit(main())
