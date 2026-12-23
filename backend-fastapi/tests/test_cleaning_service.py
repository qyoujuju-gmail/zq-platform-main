"""清洗服务测试"""
from ai_platform.knowledge.services.cleaning_service import CleaningService


def test_normalize_flat_process_rules():
    rules = CleaningService.normalize_rules({
        'remove_extra_spaces': False,
        'remove_urls_emails': True,
    })
    enabled = {r['id']: r['enabled'] for r in rules['pre_processing_rules']}
    assert enabled['remove_extra_spaces'] is False
    assert enabled['remove_urls_emails'] is True
    assert enabled['remove_consecutive_newlines'] is True


def test_clean_respects_flat_disabled_rule():
    text = 'hello    world'
    cleaned = CleaningService.clean(text, {'remove_extra_spaces': False})
    assert '    ' in cleaned
