import random
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPainter,QPen,QColor,QPainterPath,QLinearGradient
from PySide6.QtWidgets import QWidget

# top, bottom, outline, ink, radius
THEMES={
    '浮光':('#c9edf2ff','#98e2dfed','#dffbffff','#171c27',26),
    '云朵':('#fffdfbfa','#e7efe9ea','#d8ffffff','#22212a',28),
    '月影':('#da34445b','#cf1d2736','#adbec9d5','#f7f9ff',18),
    '青柚':('#d7e0f2da','#bac3ddc7','#d4f4ffed','#182b1c',30),
    '信笺':('#fffaf0e1','#f3eedcc3','#cffef7ea','#32241f',21),
    '无界':('#19060e23','#19060e23','transparent','#ffffff',10)
}

def paint(p,r,name,opacity=100,radius=0):
    top,bottom,edge,ink,default=THEMES[name]
    p.setRenderHint(QPainter.Antialiasing)
    path=QPainterPath()
    rad=radius or default
    path.addRoundedRect(r,rad,rad)
    if name in ('云朵','信笺'):
        t=QPainterPath()
        x,y=r.right()-28,r.bottom()
        t.moveTo(x-15,y-5)
        t.quadTo(x-12,y+1,x-16,y+10)
        t.quadTo(x-5,y+8,x+3,y-5)
        t.closeSubpath()
        path=path.united(t)
    p.save()
    p.setOpacity(opacity/100)
    if name!='无界':
        p.setPen(Qt.NoPen)
        for i in range(1,6):
            p.fillPath(path.translated(0,i),QColor(9,17,39,7))
    g=QLinearGradient(r.topLeft(),r.bottomLeft())
    g.setColorAt(0,QColor(top))
    g.setColorAt(1,QColor(bottom))
    p.fillPath(path,g)
    p.setPen(QPen(QColor(edge),1.15))
    p.drawPath(path)
    p.setClipPath(path)
    if name in ('浮光','青柚'):
        g=QLinearGradient(r.topLeft(),r.bottomLeft())
        for at,a in [(0,195),(.13,24),(.58,0),(.93,36),(1,151)]:
            g.setColorAt(at,QColor(255,255,255,a))
        p.fillPath(path,g)
        p.setPen(QPen(QColor(255,255,255,77),1.2))
        p.drawRoundedRect(r.adjusted(2,2,-2,-2),rad,rad)
    elif name=='信笺':
        rng=random.Random(62)
        p.setPen(QColor(116,79,38,28))
        for _ in range(min(2500,int(r.width()*r.height()/32))):
            x,y=r.x()+rng.random()*r.width(),r.y()+rng.random()*r.height()
            p.drawLine(QPointF(x,y),QPointF(x+1.5,y-.7))
    p.restore()


class Preview(QWidget):
    def select(self,name):
        self.name=name
        self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        g=QLinearGradient(0,0,self.width(),95)
        g.setColorAt(0,QColor('#637e9c'))
        g.setColorAt(1,QColor('#b89998'))
        p.fillRect(self.rect(),g)
        r=QRectF(self.width()/2-83,8,166,72)
        paint(p,r,self.name)
        p.setPen(QColor(THEMES[self.name][3]))
        x=int(r.left())+18
        p.drawText(x,33,'Stay curious.')
        p.drawLine(x,44,x+130,44)
        p.drawText(x,67,'保持好奇。')
        p.end()
