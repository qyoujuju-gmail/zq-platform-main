"""表单脚本 AI 场景化 prompt 指南"""

from .field_custom import FIELD_CUSTOM_SCRIPT_GUIDE
from .button_action import BUTTON_ACTION_SCRIPT_GUIDE
from .form_lifecycle import FORM_LIFECYCLE_SCRIPT_GUIDE
from .list_button_hook import LIST_BUTTON_HOOK_SCRIPT_GUIDE

SCENARIO_GUIDES = {
    'field_custom': FIELD_CUSTOM_SCRIPT_GUIDE,
    'button_action': BUTTON_ACTION_SCRIPT_GUIDE,
    'form_lifecycle': FORM_LIFECYCLE_SCRIPT_GUIDE,
    'list_button_hook': LIST_BUTTON_HOOK_SCRIPT_GUIDE,
}


def get_scenario_guide(script_scenario: str) -> str:
    return SCENARIO_GUIDES.get(script_scenario, '')
