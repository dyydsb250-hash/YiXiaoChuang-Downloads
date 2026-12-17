import json, time
from pathlib import Path
from PySide6.QtCore import QSettings,QTimer,Qt
from models import CATALOG,installed

def run(app,Window):
    from PySide6.QtGui import QGuiApplication
    from skin import THEMES
    import psutil
    root=Path.cwd()/'evidence'
    root.mkdir(exist_ok=True)
    s=QSettings(str(root/'smoke.ini'),QSettings.IniFormat)
    s.clear()
    s.setValue('cache',False)
    w=Window(s,True)
    w.show()
    w.activateWindow()
    proc=psutil.Process()
    result={'platform':app.platformName(),'scale':w.devicePixelRatio(),
            'tray':w.tray.isSystemTrayAvailable(),'hotkey':w.hot.key,'installed':[k for k in CATALOG if installed(k)]}
    pending=list(result['installed'])
    start=time.monotonic()
    def send():
        if not pending:
            w.show_settings()
            QTimer.singleShot(300,capture)
            return
        k=pending[0]
        a,b=k.split('_')
        s.setValue('source',a)
        s.setValue('target',b)
        w.source.setPlainText('火车六点到站。' if a=='zh' else 'The train arrives at six.')
        w.schedule()
        QTimer.singleShot(100,check)
    def check():
        text=w.result.toPlainText()
        if not text or text=='翻译中…':
            QTimer.singleShot(100,check)
            return
        result[pending.pop(0)]=text
        send()
    def capture():
        w.dialog.grab().save(str(root/'settings.png'))
        w.dialog.hide()
        w.toggle()
        w.toggle()
        result['restored']=w.isVisible()
        w.coordinator.cache_size=0
        s.setValue('source','en')
        s.setValue('target','zh')
        s.setValue('instant',False)
        w.source.setPlainText('The train arrives at six.')
        for theme in THEMES:
            s.setValue('theme',theme)
            w.apply_settings()
            w.result.setPlainText(result.get('en_zh',''))
            w.effect.setOpacity(1)
            app.processEvents()
            w.grab().save(str(root/(theme+'.png')))
        proc.cpu_percent()
        QTimer.singleShot(2000,finish)
    def finish():
        result.update(idle_cpu=proc.cpu_percent(),rss_MB=round(proc.memory_info().rss/1e6,1))
        (root/'smoke.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
        app.quit()
    QTimer.singleShot(200,send)
    QTimer.singleShot(40000,lambda:app.exit(2))
    return app.exec()
