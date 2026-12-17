"""One UI per user and interactive Windows session."""
import ctypes
import hashlib
import os
import time
from pathlib import Path
from PySide6.QtCore import QLockFile, QObject, QTimer, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket


class Instance(QObject):
    requested = Signal()

    def __init__(self, root):
        super().__init__()
        root = Path(root)
        root.mkdir(exist_ok=True, parents=True)
        session = ctypes.c_uint()
        if os.name == 'nt':
            ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(session))
        suffix = hashlib.sha256(str(root.resolve()).casefold().encode()).hexdigest()[:24]
        self.name = f'YiXiaoChuang-{suffix}-{session.value}'
        self.lock = QLockFile(str(root / (self.name+'.lock')))
        self.lock.setStaleLockTime(0)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        self.server.newConnection.connect(self.receive)
        self.debounce = QTimer(self, singleShot=True, interval=30)
        self.debounce.timeout.connect(self.requested.emit)

    def start(self):
        deadline = time.monotonic()+4
        while True:
            if self.lock.tryLock(0):
                if self.server.listen(self.name):
                    return True
                self.lock.unlock()
                raise OSError(self.server.errorString())
            peer = QLocalSocket()
            peer.connectToServer(self.name)
            if peer.waitForConnected(150):
                peer.disconnectFromServer()
                return False
            if time.monotonic() >= deadline:
                raise OSError('已有窗口正在启动或未响应，请稍后重试。')
            time.sleep(.05)

    def receive(self):
        while self.server.hasPendingConnections():
            client = self.server.nextPendingConnection()
            client.close()
            client.deleteLater()
        self.debounce.start()

    def close(self):
        self.server.close()
        self.lock.unlock()
