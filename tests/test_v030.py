import os
import sys
import subprocess
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings, Qt, QEvent, QPointF
from PySide6.QtGui import QEnterEvent
from PySide6.QtTest import QTest
from main import Window
from instance import Instance


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication(['probe','-platform','offscreen'])


def test_ten_launches(app,tmp_path):
    srv=Instance(tmp_path)
    assert srv.start()
    w=Window(QSettings(str(tmp_path/'config.ini'),QSettings.IniFormat),False)
    w.s.setValue('instant',False)
    w.source.setPlainText('请保留原文')
    w.hide()
    srv.requested.connect(w.reveal)
    code="""from instance import Instance
from PySide6.QtCore import QCoreApplication
import sys
app=QCoreApplication([])
other=Instance(sys.argv[1])
sys.exit(1 if other.start() else 0)"""
    children=[]
    try:
        for _ in range(9):
            children.append(subprocess.Popen([sys.executable,'-c',code,str(tmp_path)],cwd=Path(__file__).resolve().parents[1]))
        for i in range(400):
            QTest.qWait(50)
            if all(c.poll() is not None for c in children):
                break
        QTest.qWait(250)
        assert all(c.poll()==0 for c in children)
        assert w.isVisible() and w.source.toPlainText()=='请保留原文'
    finally:
        srv.close()
        w.close()
    assert srv.start()
    srv.close()


def test_gear_delay(app,tmp_path):
    w=Window(QSettings(str(tmp_path/'probe.ini'),QSettings.IniFormat),False)
    w.show()
    QTest.qWait(100)
    pos=QPointF(10,10)
    def enter():
        app.sendEvent(w,QEnterEvent(pos,pos,pos))
    enter()
    QTest.qWait(240)
    app.sendEvent(w,QEvent(QEvent.Leave))
    QTest.qWait(600)
    assert w.effect.opacity()>.95 and w.gear.isEnabled()
    enter()
    QTest.qWait(1100)
    assert w.effect.opacity()>.95
    app.sendEvent(w.gear,QEvent(QEvent.Leave))
    app.sendEvent(w,QEvent(QEvent.Leave))
    QTest.qWait(1200)
    assert w.effect.opacity()==0 and not w.gear.isEnabled()
    w.close()


def test_bundled(tmp_path,monkeypatch):
    import models
    from translation import Coordinator,Request
    folder=Path(__file__).resolve().parents[1]/'build'/'bundled'
    if not folder.exists():
        pytest.skip('run scripts/bundle.py first')
    monkeypatch.setattr(models,'PACKS',tmp_path)
    monkeypatch.setattr(models,'BUILTIN',folder)
    c=Coordinator()
    for text,hint in [('你好','hello'),('The book is on the table.','桌'),('火车六点到站。','train')]:
        result=c.translate(Request(text,'auto','zh'),reverse=True)
        assert hint in result.lower()
    assert len(c.registry.offline.loaded)==2
    assert not list(tmp_path.iterdir())
