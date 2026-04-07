from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from web_app.models import AppPaths


@lru_cache(maxsize=1)
def bootstrap_environment() -> AppPaths:
    web_app_dir = Path(__file__).resolve().parent
    project_root = web_app_dir.parent

    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    if str(web_app_dir) not in sys.path:
        sys.path.insert(0, str(web_app_dir))

    os.chdir(project_root)

    data_dir = web_app_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    return AppPaths(
        project_root=project_root,
        web_app_dir=web_app_dir,
        assets_dir=web_app_dir / "assets",
        data_dir=data_dir,
        streamlit_dir=web_app_dir / ".streamlit",
        documents_dir=project_root / "documents",
        memory_dir=project_root / "memory",
        faiss_index_dir=project_root / "faiss_index",
        config_path=project_root / "configs" / "config.yaml",
        session_title_map_path=data_dir / "session_titles.json",
    )


def get_app_paths() -> AppPaths:
    return bootstrap_environment()
