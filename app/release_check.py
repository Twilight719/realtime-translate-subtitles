"""离线检查冻结包，不启动托盘、全局热键、录音或更新服务。"""
import ctypes
import logging
import os

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

from .flavor import has_cuda_libs, read_marker
from .paths import resource_path
from .settings_window import SettingsWindow
from .version import __version__


def run(cfg):
    marker = read_marker()
    if not marker or marker["version"] != __version__:
        raise RuntimeError("Release version mismatch")
    device = marker["flavor"]
    if has_cuda_libs() != (device == "cuda"):
        raise RuntimeError("CUDA packaging mismatch")
    if device == "cuda":
        for name in ("cublasLt64_12.dll", "cublas64_12.dll"):
            ctypes.CDLL(resource_path(os.path.join("nvidia", "cublas", "bin", name)))

    app = QApplication([])
    if app.platformName() != "windows":
        raise RuntimeError("Expected native Windows Qt platform")
    window = SettingsWindow(cfg)
    window.setAttribute(Qt.WA_DontShowOnScreen)
    window.show()
    app.processEvents()
    if not window.isVisible() or __version__ not in window.windowTitle() or window.grab().isNull():
        raise RuntimeError("Settings window did not render")
    window.close()
    app.processEvents()

    # 有本地模型的机器额外做实际推理，不能在无 GPU 的 runner 上假装完成 CUDA 推理。
    model_dir = os.environ.get("RTS_SMOKE_MODEL")
    if model_dir:
        import numpy as np
        from faster_whisper import WhisperModel

        compute = "int8_float16" if device == "cuda" else "int8"
        model = WhisperModel(model_dir, device=device, compute_type=compute, local_files_only=True)
        if model.model.device != device:
            raise RuntimeError("Unexpected inference device")
        segments, _ = model.transcribe(np.zeros(16000, dtype=np.float32), language="en",
                                       beam_size=1, vad_filter=False)
        list(segments)
    logging.info("SMOKE_OK %s %s windows inference=%s", __version__, device, bool(model_dir))
