"""
fd-field 组件属性参考加载器

guide 文本由前端 materialComponentCatalog 生成：
  pnpm --filter @vben/web-ele generate:fd-field-ai-guide
"""
import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

logger = logging.getLogger(__name__)

_DATA_PATH = Path(__file__).resolve().parent.parent / 'data' / 'fd_field_component_guide.json'


@lru_cache(maxsize=1)
def load_fd_field_component_guide() -> Dict[str, Any]:
    if not _DATA_PATH.is_file():
        logger.warning('fd_field_component_guide.json not found: %s', _DATA_PATH)
        return {'guideText': '', 'supportedTypes': [], 'typesCount': 0}
    try:
        with _DATA_PATH.open(encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning('Failed to load fd_field_component_guide.json: %s', exc)
    return {'guideText': '', 'supportedTypes': [], 'typesCount': 0}


def get_fd_field_component_guide_text() -> str:
    return str(load_fd_field_component_guide().get('guideText') or '').strip()
