"""离线同步点测试：主动挂起翻译，验证识别、上屏、会话隔离和重试。"""

import queue
import threading
import time
import unittest
from collections import deque
from unittest.mock import Mock, patch

from app.caption_dispatch import CaptionDispatch

try:
    import main
except ImportError:  # 轻量 CI 不装 Qt、Whisper 等依赖
    main = None


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.events = queue.Queue()
        self.backend = Mock()
        self.backend.translate.return_value = "定稿"
        self.backend.translate_fast.return_value = "预览"
        self.stats = Mock()
        self.worker = CaptionDispatch({}, lambda: self.backend, self.events.put, self.stats)
        self.release = threading.Event()
        self.entered = threading.Event()
        self.addCleanup(self.release.set)
        self.addCleanup(self.worker.close)

    def send(self, text, partial=False):
        self.worker.submit(text, "en", partial, time.monotonic())

    def receive(self, kind):
        payload = self.events.get(timeout=3)
        self.assertEqual(payload["kind"], kind)
        return payload

    def slow(self, text, *args, **kwargs):
        self.entered.set()
        self.release.wait(5)
        if kwargs.get("on_delta"):
            kwargs["on_delta"]("晚到流式")
        return text + "译"

    def test_blocked_preview_cannot_delay_or_overwrite_final(self):
        self.backend.translate_fast.side_effect = self.slow
        self.send("hello", True)
        self.receive("source")
        self.assertTrue(self.entered.wait(3))
        self.send("hello there")
        self.receive("source")
        self.assertEqual(self.receive("final")["zh"], "定稿")
        self.send("next", True)
        self.receive("source")
        self.release.set()
        self.assertEqual(self.receive("live")["src"], "next")

    def test_ordered_finals_do_not_block_new_previews(self):
        self.backend.translate.side_effect = self.slow
        self.send("one")
        self.receive("source")
        self.assertTrue(self.entered.wait(3))
        self.send("two")
        self.receive("source")
        self.send("three", True)
        self.receive("source")
        self.assertEqual(self.receive("live")["zh_tail"], "预览")
        self.release.set()
        self.assertEqual([self.receive("final")["src"] for _ in range(2)], ["one", "two"])

    def test_overflow_preserves_sources_and_limits_backlog(self):
        self.backend.translate.side_effect = self.slow
        self.send("0")
        self.assertTrue(self.entered.wait(3))
        self.receive("source")
        for i in range(1, self.worker.MAX_PENDING + 2):
            self.send(str(i))
            self.assertEqual(self.receive("source")["src"], str(i))
        self.assertEqual(self.receive("skipped")["src"], "1")
        self.stats.record_drop.assert_called_once_with("定稿翻译")
        self.release.set()
        for i in [0, *range(2, self.worker.MAX_PENDING + 1)]:
            self.assertEqual(self.receive("final")["src"], str(i))
        self.receive("stream")
        self.assertEqual(self.receive("final")["src"], str(self.worker.MAX_PENDING + 1))

    def test_stale_backlog_skips_to_latest(self):
        self.backend.translate.side_effect = self.slow
        self.send("first")
        self.receive("source")
        self.assertTrue(self.entered.wait(3))
        # 明确推进排队时钟，避免依赖 Windows 两次读时钟的最小间隔。
        with patch("app.caption_dispatch.time") as clock:
            clock.monotonic.return_value = 100.0
            self.send("stale")
            self.receive("source")
            clock.monotonic.return_value += self.worker.MAX_WAIT_S + 0.1
            self.send("latest")
            self.receive("source")
            self.release.set()
            self.receive("final")
            self.assertEqual(self.receive("skipped")["src"], "stale")
            self.receive("stream")
            self.assertEqual(self.receive("final")["src"], "latest")

    def test_slow_preview_keeps_newest_source(self):
        self.backend.translate_fast.side_effect = self.slow
        self.send("hello", True)
        self.receive("source")
        self.assertTrue(self.entered.wait(3))
        self.send("hello there", True)
        self.receive("source")
        self.release.set()
        live = self.receive("live")
        self.assertEqual((live["src_tail"], live["zh_tail"]), ("hello there", "hello译"))

    def test_stop_invalidates_inflight_and_queued(self):
        done = threading.Event()
        self.stats.record.side_effect = lambda **kw: done.set()
        self.backend.translate.side_effect = self.slow
        self.send("one")
        self.assertTrue(self.entered.wait(3))
        self.send("two")
        self.receive("source")
        self.receive("source")
        self.worker.close()
        self.release.set()
        self.assertTrue(done.wait(3))
        self.assertTrue(self.events.empty())
        self.assertEqual(self.backend.translate.call_count, 1)

    def test_source_only_skips_backend(self):
        factory = Mock()
        worker = CaptionDispatch({"subtitle": {"display_mode": "src"}}, factory,
                                 self.events.put, self.stats)
        self.addCleanup(worker.close)
        for partial in (True, False):
            worker.submit("hello", "en", partial, time.monotonic())
            self.assertFalse(self.receive("source")["pending"])
        factory.assert_not_called()


@unittest.skipIf(main is None, "缺少桌面依赖")
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.cfg = {"whisper": {"model_size": "small", "device": "cpu", "compute_type": "int8"},
                    "translator": {}, "audio": {"device_name": "stub"}}
        self.events = queue.Queue()
        self.pipe = main.Pipeline(self.cfg, self.events.put)
        for name in ("pick_device", "AudioCapture", "VadSegmenter"):
            p = patch.object(main, name)
            p.start()
            self.addCleanup(p.stop)
        self.pipe._vad_loop = Mock()
        self.addCleanup(self.pipe.close)

    def test_retry_after_model_error(self):
        with patch.object(main, "Transcriber", side_effect=[RuntimeError("offline"), Mock()]):
            self.pipe.start()
            first = self.events.get(timeout=3)
            self.assertEqual(first["kind"], "model_error")
            self.assertFalse(self.pipe.models_ready)
            self.pipe.stop()
            self.pipe.start()
            self.assertEqual(self.events.get(timeout=3)["kind"], "info")
            self.assertTrue(self.pipe.models_ready)
            self.assertFalse(self.pipe.accepts(first))

    def test_asr_continues_during_blocked_request(self):
        entered = threading.Event()
        release = threading.Event()
        self.addCleanup(release.set)

        def translate(text, *args, **kwargs):
            entered.set()
            release.wait(5)
            return text + "译"

        self.pipe._transcriber = Mock()
        self.pipe._transcriber.transcribe.side_effect = lambda seg, **kw: (seg, "en")
        self.pipe._translator = Mock()
        self.pipe._translator.translate.side_effect = translate
        self.pipe.start()
        self.assertEqual(self.events.get(timeout=3)["kind"], "info")
        self.pipe._enqueue_segment("first")
        first = self.events.get(timeout=3)
        self.assertTrue(entered.wait(3))
        self.pipe._enqueue_segment("second")
        second = self.events.get(timeout=3)
        self.assertEqual((first["src"], second["src"]), ("first", "second"))
        self.assertEqual(self.pipe._transcriber.transcribe.call_count, 2)
        self.cfg["subtitle"] = {"display_mode": "src"}
        self.pipe.update_cfg(self.cfg)
        self.assertFalse(self.pipe.accepts(second))
        self.pipe._enqueue_segment("third")
        self.assertFalse(self.events.get(timeout=3)["pending"])
        self.assertEqual(self.pipe._translator.translate.call_count, 1)

    def test_late_final_updates_history_only(self):
        app = main.MainApp.__new__(main.MainApp)
        app.pipeline = self.pipe
        app.window = Mock(translation_only=False)
        app.settings_window = None
        app._display_token = None
        app._pending_history = {}
        app.history = deque()
        app.subtitle_count = 0
        self.pipe._captions = Mock()
        for seq in (1, 2):
            app._on_subtitle(dict(token=self.pipe._captions.token, kind="source", seq=seq,
                                  sentence=seq, src=str(seq), partial=False, pending=True))
        app._on_subtitle(dict(token=self.pipe._captions.token, kind="final", seq=1,
                              sentence=1, src="1", zh="first"))
        app.window.show_previous.assert_called_once_with("first")
        app.window.show_final.assert_not_called()
        self.assertEqual([r["zh"] for r in app.history], ["first", ""])
        app.clear_history()
        app._on_subtitle(dict(token=self.pipe._captions.token, kind="final", seq=2,
                              sentence=2, src="2", zh="second"))
        self.assertFalse(app.history)

    def test_ocr_source_only_stays_local(self):
        app = main.MainApp.__new__(main.MainApp)
        app.cfg = {"ocr": {"mode": "vision", "display_mode": "src"}}
        app.pipeline = Mock()
        app.bridge = Mock()
        with patch("app.ocr_tool.vision_translate_image") as vision, \
                patch("app.ocr_tool.pick_ocr_language", return_value="en-US"), \
                patch("app.ocr_tool.ocr_image", return_value="hello"), patch("main.os.remove"):
            app._ocr_worker("unused", None, "en", "zh")
        vision.assert_not_called()
        app.pipeline.get_translator.assert_not_called()
        self.assertEqual(app.bridge.ocr_result.emit.call_args.args[0]["src"], "hello")
