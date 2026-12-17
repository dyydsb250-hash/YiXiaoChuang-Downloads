import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import subprocess
import sys
from PySide6.QtCore import (Qt,QSettings,QTimer,QObject,Signal,QRunnable,QThreadPool,
    QPropertyAnimation,QRectF,QRect,QSize,QAbstractNativeEventFilter)
from PySide6.QtGui import (QColor,QIcon,QPainter,QPen,QPixmap,QFont,QKeySequence,
    QShortcut,QTextOption)
from PySide6.QtWidgets import (QApplication,QWidget,QPlainTextEdit,QVBoxLayout,
    QPushButton,QFrame,QSystemTrayIcon,QMenu,QGraphicsOpacityEffect)
from translation import Coordinator,Request
from models import DATA,CATALOG,installed
from instance import Instance
from skin import THEMES,paint
from preferences import Preferences


class Signals(QObject):
    done=Signal(int,str)


class Worker(QRunnable):
    def __init__(self,window):
        super().__init__()
        self.owner=window
        self.number=window.request_id
        self.request=Request(window.source.toPlainText(),window.s.value('source','auto'),
                             window.s.value('target','zh'))
        self.options=window.flag('online'),window.flag('reverse', self.request.source=='auto' and self.request.target=='zh')
        self.signals=Signals()
        self.signals.done.connect(window.completed)

    def run(self):
        try:
            result=self.owner.coordinator.translate(self.request,*self.options,
                    valid=lambda:self.number==self.owner.request_id)
        except Exception as exc:
            result=str(exc)
        self.signals.done.emit(self.number,result)


class Editor(QPlainTextEdit):
    composing=False
    ime=Signal()
    def inputMethodEvent(self,event):
        self.composing=bool(event.preeditString())
        super().inputMethodEvent(event)
        self.ime.emit()


class Hotkey(QAbstractNativeEventFilter):
    def __init__(self,window):
        super().__init__()
        self.window=window
        self.key=''
        self.ident=2270

    def nativeEventFilter(self,kind,message):
        if bytes(kind).startswith(b'windows'):
            msg=wintypes.MSG.from_address(int(message))
            if msg.message==0x312 and msg.wParam==self.ident:
                self.window.toggle()
                return True,0
        return False,0

    def set(self,value):
        if value==self.key:
            return True
        dll=ctypes.windll.user32
        new=4541-self.ident
        if value:
            sequence=QKeySequence(value)
            if not sequence.count():
                return False
            combo=sequence[0]
            mods=combo.keyboardModifiers()
            bits=sum(n for m,n in [(Qt.AltModifier,1),(Qt.ControlModifier,2),
                (Qt.ShiftModifier,4),(Qt.MetaModifier,8)] if m & mods)
            key=int(combo.key())
            if Qt.Key_F1<=key<=Qt.Key_F24:
                key=112+key-int(Qt.Key_F1)
            elif not (48<=key<=57 or 65<=key<=90 or key==32):
                return False
            if not bits or not dll.RegisterHotKey(None,new,bits|0x4000,key):
                return False
        if self.key:
            dll.UnregisterHotKey(None,self.ident)
        self.key,self.ident=value,new
        return True


class Window(QWidget):
    def __init__(self,settings=None,desktop=True):
        super().__init__()
        self.s=settings or QSettings('YiXiaoChuang','YiXiaoChuang')
        self.desktop=desktop
        self.coordinator=Coordinator()
        self.pool=QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.request_id=0
        self.dialog=None
        self.compact=False
        self.hot=Hotkey(self)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setMinimumSize(186,94)
        self.resize(320,120)
        self.body=QWidget(self)
        self.body.setAttribute(Qt.WA_TranslucentBackground)
        layout=QVBoxLayout(self.body)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(3)
        self.source=Editor()
        self.source.setPlaceholderText('输入文字…')
        self.result=QPlainTextEdit()
        self.result.setReadOnly(True)
        self.line=QFrame()
        self.line.setFixedHeight(1)
        self.line.setAttribute(Qt.WA_TransparentForMouseEvents)
        for box in (self.source,self.result):
            box.setFrameStyle(QFrame.NoFrame)
            box.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
            box.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            box.document().setDocumentMargin(0)
            box.setMinimumSize(0,0)
            box.viewport().setAutoFillBackground(False)
        layout.addWidget(self.source,1)
        layout.addWidget(self.line)
        layout.addWidget(self.result,1)
        self.gear=QPushButton('⚙',self)
        self.gear.setFixedSize(36,36)
        self.gear.setFocusPolicy(Qt.NoFocus)
        self.gear.setEnabled(False)
        self.gear.setCursor(Qt.PointingHandCursor)
        self.gear.setStyleSheet('border:0;padding-left:4px;background:transparent;color:white;font:18px "Segoe UI Symbol"')
        self.gear.clicked.connect(self.show_settings)
        self.gear.setAccessibleName('设置')
        self.effect=QGraphicsOpacityEffect(self.gear)
        self.gear.setGraphicsEffect(self.effect)
        self.effect.setOpacity(0)
        self.hide_gear=QTimer(self,singleShot=True,interval=800)
        self.hide_gear.setTimerType(Qt.PreciseTimer)
        self.hide_gear.timeout.connect(self.fade_out)
        self.fade=QPropertyAnimation(self.effect,b'opacity',self)
        self.idle=QTimer(self)
        self.idle.setSingleShot(True)
        self.idle.timeout.connect(self.shrink)
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.translate)
        self.source.textChanged.connect(self.schedule)
        self.source.ime.connect(self.schedule)
        for key in ('Ctrl+Return','Ctrl+Enter'):
            QShortcut(QKeySequence(key),self,activated=self.translate)
        self.apply_settings()
        if self.s.value('geometry'):
            self.restoreGeometry(self.s.value('geometry'))
        else:
            self.reset_position()
        self.ensure_visible()
        self.tray=None
        if desktop:
            QApplication.instance().installNativeEventFilter(self.hot)
            pix=QPixmap(32,32)
            pix.fill(Qt.transparent)
            p=QPainter(pix)
            p.setRenderHint(QPainter.Antialiasing)
            p.setBrush(QColor('#547592'))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(1,2,30,27,9,9)
            p.setPen(Qt.white)
            p.setFont(QFont('Microsoft YaHei UI',13))
            p.drawText(pix.rect(),Qt.AlignCenter,'译')
            p.end()
            self.setWindowIcon(QIcon(pix))
            self.tray=QSystemTrayIcon(self.windowIcon(),self)
            self.menu=QMenu()
            self.menu.addAction('显示 / 隐藏',self.toggle)
            self.menu.addAction('设置',self.show_settings)
            self.menu.addAction('恢复位置',self.reset_position)
            self.menu.addSeparator()
            self.menu.addAction('退出',QApplication.quit)
            self.tray.setContextMenu(self.menu)
            self.tray.activated.connect(lambda reason:self.toggle() if reason==QSystemTrayIcon.Trigger else None)
            self.tray.show()
            if not self.register(self.s.value('hotkey','Ctrl+Alt+Y')):
                self.tray.showMessage('译小窗','快捷键已占用，请在设置中修改')
            QApplication.instance().screenRemoved.connect(lambda *_:self.ensure_visible())
            QApplication.instance().aboutToQuit.connect(self.shutdown)

    def shutdown(self):
        self.request_id+=1
        self.pool.clear()
        self.hot.set('')
        self.tray.hide()
        if self.compact:
            self.expand()
        self.s.setValue('geometry',self.saveGeometry())
        self.s.sync()

    def register(self,key):
        return not self.desktop or self.hot.set(key)

    def flag(self,key,default=False):
        return self.s.value(key,default,type=bool)

    def apply_settings(self):
        self.theme=self.s.value('theme','浮光')
        self.tint=int(self.s.value('opacity',100))
        self.radius=int(self.s.value('radius',0))
        color=self.s.value('color','') or THEMES[self.theme][3]
        size=int(self.s.value('fontSize',15))
        font=QFont(self.s.value('font','Microsoft YaHei UI'))
        font.setPixelSize(size)
        for box in (self.source,self.result):
            box.setFont(font)
            box.setStyleSheet('background:transparent;border:0;color:'+color+';selection-background-color:#6995bf')
        self.line.setStyleSheet('background:rgba(255,255,255,130)' if QColor(color).lightness()>140 else 'background:rgba(60,65,77,75)')
        show=self.isVisible()
        flags=Qt.FramelessWindowHint|Qt.Tool
        if self.flag('top',True):
            flags|=Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        if show:
            self.show()
        if self.desktop and self.sender() is not None:
            run=QSettings(r'HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run',QSettings.NativeFormat)
            if self.flag('startup'):
                args=[sys.executable] if getattr(sys,'frozen',False) else [str(Path(sys.executable).with_name('pythonw.exe')),str(Path(__file__).resolve())]
                run.setValue('YiXiaoChuang',subprocess.list2cmdline(args))
            elif run.contains('YiXiaoChuang'):
                run.remove('YiXiaoChuang')
        self.coordinator.cache_size=100 if self.flag('cache',True) else 0
        self.clear_cache()
        self.update()
        self.schedule()

    def clear_cache(self):
        self.coordinator.clear()

    def schedule(self):
        self.request_id+=1
        self.pool.clear()
        self.timer.stop()
        self.result.clear()
        self.adjust_content()
        if self.source.toPlainText().strip() and not self.source.composing and self.flag('instant',True):
            self.timer.start(int(self.s.value('delay',500)))

    def translate(self):
        self.timer.stop()
        if self.source.composing or not self.source.toPlainText().strip():
            return
        self.request_id+=1
        self.pool.clear()
        self.result.setPlainText('翻译中…')
        self.pool.start(Worker(self))

    def completed(self,number,text):
        if number==self.request_id:
            self.result.setPlainText(text)
            self.adjust_content()

    def adjust_content(self):
        if self.flag('grow') and not self.compact:
            lines=max(box.document().documentLayout().documentSize().height() for box in (self.source,self.result))
            h=int(lines*self.source.fontMetrics().lineSpacing()*2+42)
            self.resize(self.width(),min(max(120,h),int(self.screen().availableGeometry().height()*.55)))
            self.ensure_visible()

    def paintEvent(self,event):
        p=QPainter(self)
        if self.compact:
            paint(p,QRectF(3,3,42,36),self.theme,100,18)
            p.setPen(QColor(THEMES[self.theme][3]))
            p.drawText(QRect(3,3,42,36),Qt.AlignCenter,'•••')
        else:
            # Transparent pixels pass clicks through a layered Windows window.
            # Keep only the short bridge and gear hit box interactive.
            p.fillRect(self.width()-49,0,49,36,QColor(0,0,0,1))
            paint(p,QRectF(4,4,self.width()-34,self.height()-16),self.theme,self.tint,self.radius)
        p.end()

    def resizeEvent(self,event):
        self.body.setGeometry(21,14,self.width()-68,self.height()-36)
        self.gear.move(self.width()-36,0)

    def hover(self,on):
        self.fade.stop()
        self.fade.setStartValue(self.effect.opacity())
        self.fade.setDuration((180 if on else 250) if self.flag('animate',True) else 0)
        self.fade.setEndValue(float(on))
        self.fade.start()

    def enterEvent(self,event):
        self.hide_gear.stop()
        self.gear.setEnabled(True)
        self.hover(True)
        self.idle.stop()
        super().enterEvent(event)

    def leaveEvent(self,event):
        self.hide_gear.start()
        self.idle.start(60000)
        super().leaveEvent(event)

    def fade_out(self):
        if self.gear.isDown():
            self.hide_gear.start()
            return
        if self.underMouse() or self.gear.underMouse():
            return
        self.gear.setEnabled(False)
        self.hover(False)

    def shrink(self):
        if (self.compact or not self.isVisible() or self.isActiveWindow() or self.source.composing
                or not self.flag('idle') or self.underMouse() or self.pool.activeThreadCount()):
            return
        self.large=self.size()
        self.body.hide()
        self.gear.hide()
        self.compact=True
        self.setMinimumSize(48,48)
        self.resize(48,48)

    def expand(self):
        if self.compact:
            self.compact=False
            self.setMinimumSize(186,94)
            self.resize(self.large)
            self.body.show()
            self.gear.show()
            self.ensure_visible()

    def edges(self,pos):
        edges=Qt.Edges()
        if pos.x()<10: edges|=Qt.LeftEdge
        if pos.x()>self.width()-37: edges|=Qt.RightEdge
        if pos.y()<10: edges|=Qt.TopEdge
        if pos.y()>self.height()-18: edges|=Qt.BottomEdge
        return edges

    def mouseMoveEvent(self,event):
        e=self.edges(event.position())
        cursor={Qt.LeftEdge:Qt.SizeHorCursor,Qt.RightEdge:Qt.SizeHorCursor,
                Qt.TopEdge:Qt.SizeVerCursor,Qt.BottomEdge:Qt.SizeVerCursor,
                Qt.LeftEdge|Qt.TopEdge:Qt.SizeFDiagCursor,Qt.RightEdge|Qt.BottomEdge:Qt.SizeFDiagCursor,
                Qt.RightEdge|Qt.TopEdge:Qt.SizeBDiagCursor,Qt.LeftEdge|Qt.BottomEdge:Qt.SizeBDiagCursor}
        self.setCursor(cursor.get(e,Qt.SizeAllCursor))

    def mousePressEvent(self,event):
        if self.compact:
            self.expand()
        elif event.button()==Qt.LeftButton:
            e=self.edges(event.position())
            if e:self.windowHandle().startSystemResize(e)
            else:self.windowHandle().startSystemMove()

    def show_settings(self):
        self.expand()
        if not self.dialog or not self.dialog.isVisible() and not self.dialog.task:
            if self.dialog:self.dialog.deleteLater()
            self.dialog=Preferences(self,THEMES)
            self.dialog.changed.connect(self.apply_settings)
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def reveal(self):
        self.expand()
        self.ensure_visible()
        self.showNormal()
        target=self.dialog if self.dialog and self.dialog.isVisible() else self
        target.raise_()
        target.activateWindow()
        if target is self:
            self.source.setFocus()

    def toggle(self):
        if self.isVisible() and not self.compact:
            self.hide()
        else:
            self.reveal()

    def ensure_visible(self):
        area=QApplication.screenAt(self.geometry().center())
        if not area:
            self.reset_position()
            return
        r=area.availableGeometry()
        self.resize(self.size().boundedTo(r.size()))
        self.move(max(r.left(),min(self.x(),r.right()-self.width()+1)),
                  max(r.top(),min(self.y(),r.bottom()-self.height()+1)))

    def reset_position(self):
        self.expand()
        self.resize(320,120)
        self.move(QApplication.primaryScreen().availableGeometry().center()-self.rect().center())

    def closeEvent(self,event):
        if self.tray and self.tray.isSystemTrayAvailable():
            self.hide()
            event.ignore()
        else:
            event.accept()
            if self.desktop:QApplication.quit()


if __name__=='__main__':
    app=QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    if '--smoke' in sys.argv:
        from smoke import run
        sys.exit(run(app,Window))
    instance=Instance(DATA)
    try:
        if not instance.start():
            sys.exit(0)
    except OSError as exc:
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.warning(None,'译小窗',str(exc))
        sys.exit(1)
    window=Window()
    instance.requested.connect(window.reveal)
    app.aboutToQuit.connect(instance.close)
    window.show()
    if not any(installed(key) for key in CATALOG):
        window.show_settings()
        window.dialog.tabs.setCurrentIndex(1)
    sys.exit(app.exec())

