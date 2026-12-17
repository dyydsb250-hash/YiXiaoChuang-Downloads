import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import httpx,pytest
import translation as tr
from models import installed,CATALOG,install


@pytest.mark.parametrize('pair,pattern',[('zh_en','train'),('en_zh','车'),('en_ja','列車'),('en_ko','기차')])
def test_installed_offline(monkeypatch,pair,pattern):
    if not installed(pair):
        pytest.skip('model absent')
    monkeypatch.setattr(httpx,'get',lambda *a,**k:pytest.fail('offline HTTP'))
    engine=tr.Coordinator()
    phrase='火车六点到站。' if pair=='zh_en' else 'The train arrives at six.'
    actual=engine.translate(tr.Request(phrase,'auto',pair[-2:]))
    assert pattern in actual.lower()


@pytest.mark.parametrize('error',['timeout','limit','invalid'])
def test_failure_falls_back_to_real_argos(monkeypatch,error):
    if not installed('zh_en'): pytest.skip('model absent')
    calls=[]
    def get(url,**kw):
        calls.append(url)
        if error=='timeout':raise httpx.ReadTimeout('timeout')
        return httpx.Response(429 if error=='limit' else 200,headers={'Retry-After':'100'},
                              content=b'bad json',request=httpx.Request('GET',url))
    monkeypatch.setattr(httpx,'get',get)
    engine=tr.Coordinator(cache_size=0)
    for _ in range(2):
        assert 'train' in engine.translate(tr.Request('火车六点到站。','en','zh'),True,True)
    assert len(calls)==1


def test_no_model(monkeypatch):
    monkeypatch.setattr(tr,'installed',lambda key:False)
    with pytest.raises(tr.TranslationError,match='安装'):
        tr.Coordinator().translate(tr.Request('hello','en','zh'))


def test_integrity(tmp_path):
    bad=tmp_path/'bad'
    bad.write_bytes(b'corrupt')
    with pytest.raises(ValueError,match='校验'):
        install('zh_en',bad)


def test_desktop(tmp_path):
    from main import Window,QApplication,QSettings,Qt
    from PySide6.QtTest import QTest
    app=QApplication.instance() or QApplication(['test','-platform','offscreen'])
    s=QSettings(str(tmp_path/'tmp.ini'),QSettings.IniFormat)
    w=Window(s,False)
    w.show()
    w.source.setPlainText('one')
    stale=w.request_id
    for line in ['two','three','four']:
        w.source.setPlainText(line)
        QTest.qWait(25)
    w.completed(stale,'old')
    assert not w.result.toPlainText() and w.timer.isActive()
    w.source.clear()
    assert not w.timer.isActive()
    w.show_settings()
    w.dialog.tabs.setCurrentIndex(1)
    assert not w.dialog.test.isEnabled()
    w.dialog.save()
    w.resize(190,98)
    app.processEvents()
    assert w.rect().contains(w.gear.geometry())
    w.move(-10000,-10000)
    w.ensure_visible()
    assert app.screenAt(w.geometry().center())
    w.close()
