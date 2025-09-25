from threading import Lock

class SingletonMeta(type):
    _instances = {}
    _lock = Lock()

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:  # Double-check in lock
                    cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]
