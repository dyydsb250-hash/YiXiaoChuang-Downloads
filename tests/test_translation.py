import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from translation import Coordinator, Request, ArgosProvider, TranslationError
import pytest


class Provider:
    name = 'test'
    version = '1'
    def __init__(self): self.calls = 0
    def translate(self, request):
        self.calls += 1
        return '译:' + request.text


def test_cache_and_language_pair():
    provider = Provider(); coordinator = Coordinator(provider)
    request = Request('hello', 'en', 'zh')
    assert coordinator.translate(request) == '译:hello'
    assert coordinator.translate(request) == '译:hello'
    assert provider.calls == 1
    coordinator.translate(Request('hello', 'en', 'ja'))
    assert provider.calls == 2


def test_empty_and_same_language():
    provider = Provider(); coordinator = Coordinator(provider)
    assert coordinator.translate(Request(' ', 'en', 'zh')) == ''
    assert coordinator.translate(Request('same', 'en', 'en')) == 'same'
    assert provider.calls == 0


def test_disabled_online_candidates():
    registry = Coordinator().registry
    assert [p.name for p in registry.active(False)] == ['Argos Translate']
    assert [p.name for p in registry.active(True)] == ['MyMemory','Argos Translate']
