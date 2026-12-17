from threading import Event
from PySide6.QtCore import QObject, Signal, QRunnable, QThreadPool, Qt
from PySide6.QtGui import QKeySequence,QPalette
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QWidget,
    QComboBox,QCheckBox,QSpinBox,QLabel,QPushButton,QTabWidget,QProgressBar,
    QFontComboBox,QKeySequenceEdit,QColorDialog,QMessageBox)
from models import CATALOG,installed,download,PACKS,bundled
from translation import MyMemory,Request

LANG = dict(auto='自动检测',zh='简体中文',en='英语',ja='日语',ko='韩语',es='西班牙语')


class Events(QObject):
    progress = Signal(int,int)
    done = Signal(str)


class Task(QRunnable):
    def __init__(self,key):
        super().__init__()
        self.key = key
        self.cancel = Event()
        self.events = Events()

    def run(self):
        try:
            if self.key:
                download(self.key,self.events.progress.emit,self.cancel)
                msg = '已安装' if installed(self.key) else '下载已取消'
            else:
                msg = 'MyMemory · ' + MyMemory().translate(Request('Hello world.','en','zh'))
        except Exception as exc:
            msg = '操作失败，可重试 · ' + str(exc)[:100]
        self.events.done.emit(msg)


class Preferences(QDialog):
    changed = Signal()
    def __init__(self,parent,themes):
        super().__init__(parent)
        self.s = parent.s
        self.task = None
        self.fields = {}
        self.setWindowTitle('译小窗 · 设置')
        self.setMinimumWidth(470)
        dark=self.palette().color(QPalette.Window).lightness()<128
        bg,card,ink,muted,border,accent=(
            ('#1d2430','#283343','#f1f5fc','#c2d1e1','#52647c','#a9daff') if dark else
            ('#f2f5f9','#ffffff','#1b3045','#475e75','#cbd7e2','#225c87'))
        self.setStyleSheet(f'''
            QDialog {{background:{bg};color:{ink}}}
            QTabWidget::pane {{background:{card};border:1px solid {border};border-radius:8px}}
            QTabBar::tab {{background:{bg};color:{muted};padding:9px 16px}}
            QTabBar::tab:selected {{background:{card};color:{accent}}}
            QLabel,QCheckBox {{background:transparent;color:{ink};padding:2px}}
            QCheckBox::indicator {{width:13px;height:13px;border:2px solid {muted};border-radius:4px;background:{card}}}
            QCheckBox::indicator:checked {{background:{accent};border-color:{accent}}}
            QCheckBox::indicator:hover {{border-color:{accent}}}
            QPushButton,QComboBox,QSpinBox,QKeySequenceEdit,QLineEdit,QAbstractItemView {{
                background:{card};color:{ink};border:1px solid {border};border-radius:5px;padding:5px 8px}}
            QPushButton:hover,QComboBox:focus {{border-color:{accent}}}
            QPushButton:disabled {{background:{bg};color:{muted}}}
            QPushButton#apply {{background:#285e87;color:white;padding:8px}}
        ''')
        layout=QVBoxLayout(self)
        tabs=QTabWidget()
        layout.addWidget(tabs)
        def page(title):
            widget=QWidget()
            tabs.addTab(widget,title)
            f=QFormLayout(widget)
            f.setContentsMargins(18,20,18,20)
            f.setVerticalSpacing(12)
            return f
        def note(string):
            label=QLabel(string)
            label.setWordWrap(True)
            label.setStyleSheet('color:'+muted)
            form.addRow(label)
            return label
        def field(key,title,default,values=None):
            if isinstance(default,bool):
                w=QCheckBox(title)
                w.setChecked(self.s.value(key,default,type=bool))
                read=w.isChecked
                form.addRow(w)
            elif isinstance(default,int):
                w=QSpinBox()
                w.setRange(*values)
                w.setValue(int(self.s.value(key,default)))
                read=w.value
                form.addRow(title,w)
            else:
                w=QComboBox()
                for code,name in values.items():
                    w.addItem(name,code)
                w.setCurrentIndex(max(0,w.findData(self.s.value(key,default))))
                read=w.currentData
                form.addRow(title,w)
            self.fields[key]=read
            return w
        form=page('翻译')
        source=field('source','原文语言','auto',LANG)
        target=field('target','目标语言','zh',{k:v for k,v in LANG.items() if k!='auto'})
        reverse=field('reverse','双向翻译',source.currentData()=='auto' and target.currentData()=='zh')
        self.direction=note('')
        self.source_box,self.target_box,self.reverse_box=source,target,reverse
        def adjust_pair():
            a,b=source.currentData(),target.currentData()
            if a=='auto' and b!='zh' or a==b or b in ('ja','ko') and not self.online.isChecked():
                reverse.setChecked(False)
            self.describe_pair()
        source.currentIndexChanged.connect(adjust_pair)
        target.currentIndexChanged.connect(adjust_pair)
        reverse.toggled.connect(self.describe_pair)
        field('instant','输入后即时翻译',True)
        field('delay','延迟（毫秒）',500,(150,3000))
        note('Ctrl + Enter 立即翻译。仅离线时请使用已安装的方向。')
        field('cache','仅在内存缓存最近 100 条',True)
        clear=QPushButton('清空翻译缓存')
        clear.clicked.connect(parent.clear_cache)
        form.addRow(clear)
        form=page('引擎')
        note('默认仅离线。中英双向语言包随安装版提供。')
        self.online=field('online','优先使用 MyMemory 在线翻译，失败时转离线',False)
        note('关闭即仅离线。启用后原文将发送至 MyMemory，服务方可能长期保存并与翻译伙伴共享。匿名 5,000 字符/日，单段最多 500 字节。超长或多段直接使用 Argos。')
        test=QPushButton('测试 MyMemory · 发送 Hello world.')
        test.setEnabled(self.online.isChecked())
        self.online.toggled.connect(lambda v:test.setEnabled(v and not self.task))
        self.online.toggled.connect(self.describe_pair)
        test.clicked.connect(lambda:self.start(''))
        self.test=test
        form.addRow(test)
        note('Argos 离线包 · 手动下载仅访问官方模型地址，不发送原文。')
        self.buttons={}
        for key,spec in CATALOG.items():
            a,b=key.split('_')
            button=QPushButton()
            button.clicked.connect(lambda checked=False,k=key:self.manage(k))
            self.buttons[key]=button
            form.addRow(f'{LANG[a]} → {LANG[b]}    {spec["bytes"]/1e6:.1f} MB',button)
        self.progress=QProgressBar()
        self.progress.hide()
        form.addRow(self.progress)
        note('Google 和 Bing 暂不可用。测试连接只发送上方测试句。')
        self.status=note('')
        self.refresh()
        form=page('外观')
        theme=field('theme','皮肤','浮光',{t:t for t in themes})
        from skin import Preview
        preview=Preview()
        preview.setFixedHeight(95)
        theme.currentTextChanged.connect(preview.select)
        preview.select(theme.currentText())
        form.addRow(preview)
        font=QFontComboBox()
        font.setCurrentText(self.s.value('font','Microsoft YaHei UI'))
        self.fields['font']=font.currentText
        form.addRow('字体',font)
        field('fontSize','字号（像素）',15,(11,32))
        field('opacity','底色不透明度（%）',100,(20,100))
        field('radius','圆角（0 使用皮肤默认值）',0,(0,48))
        self.color=self.s.value('color','')
        color=QPushButton(self.color or '使用皮肤文字颜色')
        def pick():
            c=QColorDialog.getColor(parent=self)
            if c.isValid():
                self.color=c.name()
                color.setText(self.color)
        color.clicked.connect(pick)
        reset=QPushButton('恢复皮肤色')
        def reset_color():
            self.color=''
            color.setText('使用皮肤文字颜色')
        reset.clicked.connect(reset_color)
        form.addRow(reset,color)
        self.fields['color']=lambda:self.color
        field('animate','淡入淡出',True)
        note('使用半透明材质，当前未启用系统背景模糊。')
        form=page('系统')
        field('top','窗口始终置顶',True)
        field('grow','根据内容自动增高',False)
        field('idle','离开窗口 60 秒后收缩',False)
        field('startup','登录 Windows 时启动',False)
        hot=QKeySequenceEdit(QKeySequence(self.s.value('hotkey','Ctrl+Alt+Y')))
        hot.setMaximumSequenceLength(1)
        self.fields['hotkey']=lambda:hot.keySequence().toString()
        form.addRow('显示 / 隐藏',hot)
        reset=QPushButton('恢复默认位置')
        reset.clicked.connect(parent.reset_position)
        form.addRow(reset)
        note('在气泡边缘调整大小，拖动内边距或分隔线移动。托盘菜单可以重新显示、打开设置或退出。')
        save=QPushButton('保存并应用')
        save.setObjectName('apply')
        save.clicked.connect(self.save)
        layout.addWidget(save)
        self.tabs=tabs

    def describe_pair(self,*_):
        a,b=self.source_box.currentData(),self.target_box.currentData()
        both=self.reverse_box.isChecked()
        if a=='auto' and b=='zh' and both:
            info='中文自动译成英语，英语译成简体中文。混排时可手选原文语言。'
        elif a==b:
            info='原文和目标相同，请选择不同语言。'
        elif a=='auto' and both:
            info='自动双向仅适用于中英互译，请手选两种语言。'
        else:
            pairs=[(a,b)] if a!='auto' else [('zh' if b=='en' else 'en',b)]
            if both:
                pairs.append((b,a))
            parts=[]
            for src,dst in pairs:
                key=src+'_'+dst
                state=('已就绪' if key in CATALOG and installed(key) else
                       '请在引擎页下载' if key in CATALOG else '仅在线' if self.online.isChecked() else '离线不支持')
                parts.append(f'{LANG[src]} → {LANG[dst]} · {state}')
            info='  /  '.join(parts)
        self.direction.setText(info)

    def refresh(self):
        self.describe_pair()
        for key,button in self.buttons.items():
            if bundled(key) and installed(key):
                button.setEnabled(False)
                button.setText('已内置')
                continue
            button.setEnabled(not self.task or self.task.key==key)
            button.setText('取消下载' if self.task and self.task.key==key else
                           '已安装 · 移除' if installed(key) else '修复' if (PACKS/key).exists() else '下载')

    def manage(self,key):
        if bundled(key) and installed(key):return
        if self.task:
            self.task.cancel.set()
            return
        if installed(key):
            if QMessageBox.question(self,'移除语言包','移除后需要重新下载，确定移除？')==QMessageBox.Yes:
                import shutil
                folder=PACKS/key
                if folder.resolve().parent==PACKS.resolve() and not folder.is_symlink():
                    shutil.rmtree(folder)
                    self.parent().coordinator.registry.offline.loaded.pop(key,None)
                    self.parent().clear_cache()
                    self.refresh()
        else:
            self.start(key)

    def start(self,key):
        if self.task:
            return
        self.task=Task(key)
        self.status.setText('正在连接…')
        self.task.events.progress.connect(self.update_progress)
        self.task.events.done.connect(self.finish)
        self.test.setEnabled(False)
        self.refresh()
        QThreadPool.globalInstance().start(self.task)

    def update_progress(self,done,total):
        self.progress.show()
        self.progress.setMaximum(total)
        self.progress.setValue(done)
        self.status.setText(f'{done/1e6:.1f} / {total/1e6:.1f} MB')

    def finish(self,msg):
        self.task=None
        self.progress.hide()
        self.status.setText(msg)
        self.refresh()
        self.test.setEnabled(self.online.isChecked())
        if msg=='已安装':
            self.parent().schedule()

    def save(self):
        values={k:read() for k,read in self.fields.items()}
        a,b=values['source'],values['target']
        if a==b or (values['reverse'] and a=='auto' and b!='zh'):
            QMessageBox.warning(self,'双向翻译','请选择两种不同的具体语言')
            return
        if not values['online']:
            forward=any(k.endswith('_'+b) for k in CATALOG) if a=='auto' else a+'_'+b in CATALOG
            if not forward or (values['reverse'] and a!='auto' and b+'_'+a not in CATALOG):
                QMessageBox.warning(self,'离线翻译','当前仅支持中英互译、英译日和英译韩。请更换方向或启用在线翻译。')
                return
        if values['hotkey']!=self.s.value('hotkey','Ctrl+Alt+Y') and not self.parent().register(values['hotkey']):
            QMessageBox.warning(self,'快捷键','快捷键无效或被占用，请选择其他组合')
            return
        for k,v in values.items():
            self.s.setValue(k,v)
        self.s.sync()
        self.test.setEnabled(values['online'])
        self.changed.emit()
        self.accept()
