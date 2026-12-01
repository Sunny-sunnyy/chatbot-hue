"""Compatibility CLI shim for `ingestion.incremental_update`."""

from ingestion.incremental_update import (
    SERVER_PORT as CONG_SERVER,
)
from ingestion.incremental_update import (
    ServerRunningError as ServerDangChay,
)
from ingestion.incremental_update import (
    is_server_running as server_dang_chay,
)
from ingestion.incremental_update import main, sync_incremental_index


def dong_bo(*, chi_xem: bool = False, kho=None, collection=None, thu_muc_ban_ghi=None, client=None):
    return sync_incremental_index(
        dry_run=chi_xem, corpus_dir=kho, collection=collection, build_record_dir=thu_muc_ban_ghi, client=client
    )


__all__ = ["CONG_SERVER", "ServerDangChay", "dong_bo", "main", "server_dang_chay"]

if __name__ == "__main__":
    main()
