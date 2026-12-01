"""Compatibility CLI shim for `ops.propose_corpus_edit`."""

import sys

from ops.propose_corpus_edit import main

if __name__ == "__main__":
    sys.exit(main())
