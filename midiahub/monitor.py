"""Native Watchdog events, bounded candidate checks on a worker thread."""
import queue
import threading
import time
from pathlib import Path
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
from PyQt6.QtCore import QObject, pyqtSignal


class OutputMonitor(QObject):
    detected = pyqtSignal(str, str)
    failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.observer = None
        self.stop_event = threading.Event()
        self.worker = None
        self.events = None

    def start(self, runs, root):
        self.stop()
        self.stop_event = threading.Event()
        events = queue.Queue(maxsize=2048)
        self.events = events
        overflow = threading.Event()
        self.observer = Observer()
        destinations = []
        for run in runs:
            if run['status'] not in ('Aguardando ação no Claude', 'Saída detectada'):
                continue
            folder = Path(root) / run['output']
            if not folder.is_dir():
                continue
            destinations.append((run['id'], folder, set(run['results'])))

        class Handler(FileSystemEventHandler):
            def __init__(self, run_id):
                super().__init__()
                self.run_id = run_id

            def on_any_event(self, event):
                if event.is_directory or event.event_type not in ('created', 'modified', 'moved'):
                    return
                try:
                    events.put_nowait((self.run_id, getattr(event, 'dest_path', '') or event.src_path))
                except queue.Full:
                    overflow.set()

        for run_id, folder, _ in destinations:
            self.observer.schedule(Handler(run_id), str(folder), recursive=False)
        if not destinations:
            self.observer = None
            return

        def reconcile():
            for run_id, folder, _ in destinations:
                try:
                    for p in folder.iterdir():
                        if p.is_file():
                            events.put_nowait((run_id, str(p)))
                except (OSError, queue.Full) as exc:
                    self.failed.emit(f'Monitoramento: {exc}')

        def work():
            pending, seen = {}, {(rid, str(Path(p))) for rid, _, results in destinations for p in results}
            reconcile()
            while not self.stop_event.is_set():
                try:
                    key = events.get(timeout=0.5 if pending else 3)
                    if key is None:
                        break
                    if key not in seen and not Path(key[1]).name.startswith('.') and Path(key[1]).suffix.lower() not in ('.tmp', '.part', '.crdownload'):
                        pending[key] = (None, time.monotonic(), 0)
                except queue.Empty:
                    pass
                if overflow.is_set():
                    overflow.clear()
                    reconcile()
                now = time.monotonic()
                for key, (previous, checked, attempts) in list(pending.items()):
                    if now - checked < 2:
                        continue
                    try:
                        stat = Path(key[1]).stat()
                        signature = (stat.st_size, stat.st_mtime_ns)
                        if signature == previous:
                            seen.add(key)
                            del pending[key]
                            self.detected.emit(*key)
                        elif attempts >= 60:
                            del pending[key]
                        else:
                            pending[key] = (signature, now, attempts + 1)
                    except OSError:
                        pending.pop(key, None)

        self.observer.start()
        self.worker = threading.Thread(target=work, daemon=True, name='HubCandidates')
        self.worker.start()

    def stop(self):
        self.stop_event.set()
        if self.events:
            try:
                self.events.put_nowait(None)
            except queue.Full:
                pass
        if self.observer:
            self.observer.stop()
            self.observer.join(timeout=5)
            self.observer = None
        if self.worker:
            self.worker.join(timeout=4)
            self.worker = None
