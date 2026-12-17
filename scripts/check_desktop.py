"""Exercise our Qt widgets on Windows with temporary settings and no system writes."""
from pathlib import Path
import sys, time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import QApplication,Window,QSettings,QColor,Qt
from PySide6.QtGui import QPalette,QEnterEvent
from PySide6.QtCore import QPoint,QPointF,QEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel
import models
out=Path('build/check')
out.mkdir(exist_ok=True,parents=True)
import preferences
preferences.PACKS=models.PACKS=out/'blank'
models.BUILTIN=Path('build/bundled').resolve()
app=QApplication([])
app.setQuitOnLastWindowClosed(False)
def wait_translation(w):
    deadline=time.monotonic()+40
    while time.monotonic()<deadline:
        app.processEvents()
        time.sleep(.03)
        if w.result.toPlainText() not in ('','翻译中…'):
            return
    raise TimeoutError(w.result.toPlainText())

for dark in [False,True]:
    pal=QPalette()
    pal.setColor(QPalette.Window,QColor('#171717' if dark else '#ffffff'))
    pal.setColor(QPalette.WindowText,QColor('white' if dark else 'black'))
    app.setPalette(pal)
    s=QSettings(str(out/'settings.ini'),QSettings.IniFormat)
    s.clear()
    w=Window(s,False)
    w.show()
    QTest.qWait(150)
    def enter(widget):
        pos=QPointF(12,15)
        app.sendEvent(widget,QEnterEvent(pos,pos,widget.mapToGlobal(pos)))
    enter(w)
    QTest.qWait(240)
    assert w.effect.opacity()>.95
    app.sendEvent(w,QEvent(QEvent.Leave))
    QTest.qWait(550)
    assert w.gear.isEnabled() and w.effect.opacity()>.95
    enter(w)
    enter(w.gear)
    QTest.qWait(1100)
    assert w.gear.isEnabled() and w.effect.opacity()>.95
    assert w.childAt(w.gear.pos()+QPoint(5,8)) is w.gear
    QTest.mouseClick(w.gear,Qt.LeftButton,pos=QPoint(5,8))
    QTest.qWait(100)
    assert w.dialog and w.dialog.isVisible()
    d=w.dialog
    d.grab().save(str(out/f'trans-{dark}.png'))
    d.tabs.setCurrentIndex(1)
    QTest.qWait(120)
    d.grab().save(str(out/f'engine-{dark}.png'))
    assert d.buttons['zh_en'].text()=='已内置'
    assert d.buttons['en_zh'].text()=='已内置'
    assert d.buttons['en_ko'].text()=='下载'
    assert not d.test.isEnabled()
    d.online.setChecked(True)
    assert d.test.isEnabled()
    d.online.setChecked(False)
    d.hide()
    w.source.setPlainText('你好')
    wait_translation(w)
    print(dark, w.result.toPlainText())
    assert 'hello' in w.result.toPlainText().lower()
    w.source.setPlainText('The train arrives at six.')
    wait_translation(w)
    assert '车' in w.result.toPlainText()
    w.grab().save(str(out/f'bubble-{dark}.png'))
    w.close()
    w.deleteLater()
    QTest.qWait(50)
print('desktop checks passed')
