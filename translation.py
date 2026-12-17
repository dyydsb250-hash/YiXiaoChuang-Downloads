from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import os
import re
import time
from typing import Protocol
from threading import Lock

from models import CATALOG, DATA, model_path, installed


class TranslationError(Exception):
    pass


class Cancelled(TranslationError):
    pass


@dataclass(frozen=True)
class Request:
    text: str
    source: str
    target: str


class TranslationProvider(Protocol):
    name: str
    version: str
    online: bool
    def supported_languages(self): ...
    def health(self): ...
    def translate(self, request): ...


def detect(text):
    if re.search('[ぁ-ヿ]', text):
        return 'ja'
    if re.search('[가-힣]', text):
        return 'ko'
    if re.search('[一-鿿]', text):
        return 'zh'
    if re.search('[ñáéíóú¿¡]', text.lower()):
        return 'es'
    if re.search('[a-zA-Z]', text):
        return 'en'
    if any(ch.isalpha() for ch in text):
        raise TranslationError('请在设置中选择原文语言')
    return ''


class ArgosProvider:
    name = 'Argos Translate'
    version = '1.11.0/' + '/'.join(s['sha256'][:12] for s in CATALOG.values())
    online = False

    def __init__(self):
        self.loaded = OrderedDict()

    def supported_languages(self):
        return [key for key in CATALOG if installed(key)]

    def health(self):
        return '、'.join(self.supported_languages()) or '未安装语言包'

    def load(self, key):
        if key in self.loaded:
            self.loaded.move_to_end(key)
            return self.loaded[key]
        import ctranslate2
        for category in ('DATA', 'CACHE', 'CONFIG'):
            os.environ['XDG_' + category + '_HOME'] = str(DATA / category)
        from argostranslate.package import Package
        path = model_path(key)
        pkg = Package(path)
        # Byte streams also work with non-ASCII Windows installation paths.
        import sentencepiece
        pkg.tokenizer.processor = sentencepiece.SentencePieceProcessor(
            model_proto=(path / 'sentencepiece.model').read_bytes())
        model = path / 'model'
        if len(self.loaded) >= 2:
            self.loaded.popitem(last=False)
        try:
            engine = ctranslate2.Translator(str(model), device='cpu', intra_threads=4)
        except RuntimeError:
            engine = ctranslate2.Translator('model', files={
                f.name: f.read_bytes() for f in model.iterdir() if f.is_file()
            }, device='cpu', intra_threads=4)
        self.loaded[key] = pkg, engine
        return pkg, engine

    def translate(self, request):
        key = request.source + '_' + request.target
        if key not in CATALOG:
            raise TranslationError('暂不支持此离线方向，请在设置中查看语言包')
        if not installed(key):
            raise TranslationError('请在设置中安装离线包 ' + key.replace('_',' → '))
        try:
            pkg, engine = self.load(key)
            def sentence(m):
                raw = m.group()
                if not raw.strip():
                    return raw
                text = raw.strip()
                # Preserve sentence boundaries while reducing short English
                # sentences' sensitivity to terminal punctuation.
                period = key=='en_zh' and text.endswith('.') and text.count('.')==1 and len(text)>2
                tokens = pkg.tokenizer.encode(text[:-1] if period else text)
                chunks = [tokens[i:i+200] for i in range(0,len(tokens),200)]
                results = engine.translate_batch(chunks, beam_size=4, replace_unknowns=True,
                    length_penalty=1.0 if key=='en_ja' else .7 if key=='en_zh' else .2,
                    no_repeat_ngram_size=3, max_batch_size=8, max_input_length=0)
                out = ' '.join(pkg.tokenizer.decode(x.hypotheses[0]).strip() for x in results)
                # A very short declarative input sometimes produces an invented
                # follow-up question. Retry with normalized casing and punctuation.
                if (key=='en_zh' and re.fullmatch(r'[A-Za-z]+(?: [a-z]+){0,2}[.!]?',text)
                        and (out.endswith(('?', '？')) or re.search('[\ue000-\uf8ff⁇]',out))):
                    alternate = pkg.tokenizer.encode(text.rstrip('.!').lower()+'.')
                    batch = engine.translate_batch([alternate],beam_size=4,length_penalty=.7,
                                                   no_repeat_ngram_size=3,max_decoding_length=40)
                    clean = pkg.tokenizer.decode(batch[0].hypotheses[0]).strip()
                    if clean and not re.search('[\ue000-\uf8ff⁇]',clean):
                        out = re.sub(r'[,，][^,，]+[?？]$', '', clean)
                if period and out and out[-1] not in '。！？.!?':
                    out += '。'
                return raw[:len(raw)-len(raw.lstrip())]+out+raw[len(raw.rstrip()):]
            return re.sub(r'[^\r\n]+?(?:[。！？]+|[.!?]+(?=\s|$)|(?=[\r\n]|$))',
                          sentence, request.text)
        except Exception as exc:
            raise TranslationError('离线推理失败，请检查语言包或运行库') from exc


class MyMemory:
    name, version, online = 'MyMemory', 'get-v1', True
    codes = dict(en='en', zh='zh-CN', ko='ko', ja='ja', es='es')

    def __init__(self):
        self.until = 0

    def supported_languages(self):
        return list(self.codes)

    def health(self):
        return '暂时限流或不可用' if time.monotonic() < self.until else '可测试连接'

    def translate(self, request):
        if self.until > time.monotonic():
            raise TranslationError('MyMemory 暂停请求，请稍后重试')
        if len(request.text.encode()) > 500 or len(request.text.strip().splitlines()) != 1:
            raise TranslationError('MyMemory 仅支持单段且不超过 500 字节')
        import httpx
        try:
            pair = self.codes[request.source] + '|' + self.codes[request.target]
            response = httpx.get('https://api.mymemory.translated.net/get',
                params={'q':request.text,'langpair':pair},timeout=6)
            if response.status_code in (429,503):
                value = response.headers.get('retry-after','60')
                try:
                    wait = int(value)
                except ValueError:
                    wait = (parsedate_to_datetime(value)-datetime.now(timezone.utc)).total_seconds()
                self.until = time.monotonic()+max(wait,60)
                raise TranslationError('MyMemory 限流或服务繁忙')
            response.raise_for_status()
            data = response.json()
            if data.get('quotaFinished') or str(data.get('responseStatus')) == '429':
                self.until = time.monotonic()+86400
                raise TranslationError('MyMemory 今日额度已用完')
            text = data['responseData']['translatedText']
            if (str(data['responseStatus']) != '200' or not isinstance(text,str)
                    or not text.strip() or 'MYMEMORY WARNING' in text.upper()):
                raise ValueError()
            return text
        except TranslationError:
            raise
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            self.until = time.monotonic()+60
            raise TranslationError('MyMemory 超时、网络或响应异常') from exc


class ProviderRegistry:
    candidates = ('Google','Bing','MyMemory','Argos Translate')
    disabled = {'Google':'未确认免密授权','Bing':'未确认免密授权'}

    def __init__(self):
        self.offline, self.backup = ArgosProvider(), MyMemory()

    def active(self, online):
        return [self.backup,self.offline] if online else [self.offline]


class TranslationCoordinator:
    def __init__(self, provider=None, cache_size=100):
        self.registry = ProviderRegistry()
        self.provider = provider
        self.cache_size = cache_size
        self.cache = OrderedDict()
        self.lock = Lock()
        self.generation = 0

    def clear(self):
        with self.lock:
            self.cache.clear()
            self.generation += 1

    def translate(self, request, online=False, reverse=False, valid=lambda:True):
        if not request.text.strip():
            return ''
        source, target = request.source, request.target
        if reverse and source=='auto' and target=='zh':
            source = detect(request.text)
            if source=='zh':
                target='en'
        elif reverse:
            if source == 'auto' or source == target:
                raise TranslationError('双向模式需指定两种不同语言')
            if detect(request.text) == target:
                source,target = target,source
        elif source == 'auto':
            source = detect(request.text)
        if not source or source == target:
            return request.text
        request = Request(request.text,source,target)
        errors = []
        providers = [self.provider] if self.provider else self.registry.active(online)
        for provider in providers:
            if not valid():
                raise Cancelled()
            key = provider.name,provider.version,request
            with self.lock:
                generation = self.generation
                if self.cache_size and key in self.cache:
                    self.cache.move_to_end(key)
                    return self.cache[key]
            try:
                result = provider.translate(request)
                if not result.strip():
                    raise TranslationError('引擎未返回译文')
            except TranslationError as exc:
                errors.append(str(exc))
                continue
            with self.lock:
                if self.cache_size and generation == self.generation and valid():
                    self.cache[key] = result
                    while len(self.cache) > self.cache_size:
                        self.cache.popitem(last=False)
            return result
        raise TranslationError(' · '.join(errors))


Coordinator = TranslationCoordinator
