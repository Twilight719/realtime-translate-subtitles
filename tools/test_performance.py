"""v1.5.0 性能策略回归。无需联网或麦克风。"""
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock, patch

from app.caption_dispatch import CaptionDispatch, Caption
from app.performance import HybridRecognizer, LanguageLock, model_options
from app.translator import FallbackTranslator, build_chain
from app.translator.base import Translator

try:
    import main
    import numpy as np
    from app.vad import BackgroundFilter, VadSegmenter
except ImportError:
    main = None


class Backend(Translator):
    def __init__(self, name):
        self.name = name
        self.calls = 0

    def translate(self, text, src_lang, target="zh"):
        self.calls += 1
        return self.name


class PerformanceTests(unittest.TestCase):
    def test_speed_learns_by_language_pair(self):
        a, b = Backend("a"), Backend("b")
        chain = FallbackTranslator([a, b], "speed")
        for pair, first, second in [(("en", "zh"), a, b), (("ja", "zh"), b, a)]:
            chain._measure(first, pair, 0.05, True)
            chain._measure(second, pair, 1.5, True)
        self.assertEqual(chain.translate("test", "en"), "a")
        self.assertEqual(chain.translate("test", "ja"), "b")
        for _ in range(6):
            chain._measure(a, ("en", "zh"), 0.02, False)
        self.assertEqual(chain.translate("again", "en"), "b")
        rows, _ = chain.metrics()
        self.assertLess(rows[0]["success"], 0.6)

    def test_free_never_builds_paid(self):
        cfg = {"strategy": "free", "order": ["llm_api", "index_api"],
               "llm_api": {"api_key": "test"}}
        with patch("app.translator.LlmApiTranslator") as api:
            chain = build_chain(cfg)
            self.assertEqual([x.name for x in chain.backends], ["index_api"])
            api.assert_not_called()

    def test_quality_glossary_and_manual(self):
        a, b = Backend("youdao_web"), Backend("index_api")
        chain = FallbackTranslator([a, b], "quality", ["mana=魔力"])
        chain._measure(a, ("en", "zh"), 0.1, True)
        chain._measure(b, ("en", "zh"), 4, True)
        self.assertEqual(chain.translate("Mana", "en"), "index_api")
        self.assertEqual(FallbackTranslator([a, b]).translate("Mana", "en"), "youdao_web")

    def test_coalesce_inflight(self):
        backend = Backend("web")
        chain = FallbackTranslator([backend])
        gate, entered = threading.Event(), threading.Event()

        def slow(*args):
            entered.set()
            gate.wait(3)
            return "translated"

        backend.translate = Mock(side_effect=slow)
        with ThreadPoolExecutor(max_workers=2) as pool:
            one = pool.submit(chain.translate_fast, "hello", "en")
            self.assertTrue(entered.wait(2))
            two = pool.submit(chain.translate, "hello", "en")
            until = time.monotonic() + 2
            while not chain.metrics()[1] and time.monotonic() < until:
                time.sleep(0.005)
            gate.set()
            self.assertEqual([one.result(), two.result()], ["translated"] * 2)
        self.assertEqual(backend.translate.call_count, 1)
        self.assertEqual(chain.metrics()[1], 1)
        self.assertEqual(chain.metrics()[0][0]["samples"], 1)

    def test_hybrid_and_fallback(self):
        precise, fast = Mock(), Mock()
        precise.transcribe.return_value = ("full", "ja")
        fast.transcribe.return_value = ("preview", "ja")
        model = HybridRecognizer(precise, fast)
        for partial, lang, expected in [(True, "ja", "preview"), (False, "ja", "full"),
                                        (True, "ru", "full"), (True, None, "full")]:
            self.assertEqual(model.recognize([], lang, "", partial, None)[0], expected)
        self.assertEqual(fast.transcribe.call_count, 1)
        fast.transcribe.return_value = ("wrong", "ko")
        self.assertEqual(model.recognize([], None, None, True, "ja")[0], "full")

    def test_lock_switch_expire(self):
        lock = LanguageLock()
        for _ in range(2):
            lock.observe("ja")
        self.assertIsNone(lock.locked)
        lock.observe("ja")
        self.assertEqual(lock.locked, "ja")
        lock.observe("en")
        self.assertIsNone(lock.locked)
        for _ in range(2):
            lock.observe("en")
        self.assertEqual(lock.locked, "en")
        lock.updated -= 31
        self.assertIsNone(lock.locked)

    def test_low_memory_preserves_settings(self):
        cfg = {"performance": {"low_vram": True},
               "whisper": {"device": "cuda", "compute_type": "float16"}}
        self.assertEqual(model_options(cfg)["compute_type"], "int8_float16")
        self.assertEqual(cfg["whisper"]["compute_type"], "float16")

    def test_render_first_and_last(self):
        emit, translator = Mock(), Mock()

        def stream(*args, on_delta, **kw):
            for acc in ("A", "AB", "ABC"):
                on_delta(acc)
            return "ABCD"

        translator.translate.side_effect = stream
        worker = CaptionDispatch({"subtitle": {"display_mode": "src"}}, lambda: translator, emit, Mock())
        with patch("app.caption_dispatch.time") as clock:
            clock.monotonic.return_value = 5
            worker._translate_final(Caption(0, 0, "test", "en", False, 5, 5))
        self.assertEqual([c.args[0]["zh"] for c in emit.call_args_list], ["A", "ABCD"])
        worker.close()


@unittest.skipIf(main is None, "需要桌面依赖")
class AudioTests(unittest.TestCase):
    def test_filter_reduces_background(self):
        filt = BackgroundFilter()
        tone = np.sin(np.arange(512) * np.pi / 8).astype(np.float32)
        for _ in range(40):
            filtered = filt.process(tone, 0)
        self.assertLess(np.linalg.norm(filtered), np.linalg.norm(tone) * 0.65)
        voice = np.sin(np.arange(512) * np.pi / 4).astype(np.float32)
        for _ in range(3):
            mixed = filt.process(tone + voice, 1)
        self.assertGreater(np.dot(mixed, voice), 0.8 * np.dot(voice, voice))

    def test_adaptive_timing_and_spikes(self):
        emitted = []
        with patch("app.vad.SileroVad"):
            seg = VadSegmenter(emitted.append, adaptive=True, denoise=True, min_silence_ms=320)
        frame = np.ones(512, np.float32)
        def feed(p, n):
            seg.vad.speech_prob.return_value = p
            for _ in range(n):
                seg.feed(frame)
        feed(1, 1)
        feed(0, 15)
        self.assertFalse(emitted)
        feed(1, 35)
        self.assertLess(seg.min_silence_frames, 10)
        for _ in range(2):
            feed(0, 4)
            feed(1, 5)
        self.assertGreater(seg.min_silence_frames, 10)
        feed(0, 15)
        self.assertEqual(len(emitted), 1)

    def test_idle_releases_and_wakes(self):
        from queue import Queue
        queue = Queue()
        cfg = {"audio": {"device_name": "test"}, "translator": {},
               "performance": {"idle_minutes": 0.002},
               "whisper": {"device": "cpu", "compute_type": "int8", "model_size": "tiny"},
               "subtitle": {"display_mode": "src"}}
        p = main.Pipeline(cfg, queue.put)
        p._vad_loop = Mock()
        with patch("main.AudioCapture"), patch("main.pick_device"), patch("main.VadSegmenter"), \
                patch("main.Transcriber") as model:
            model.return_value.transcribe.return_value = ("wake", "en")
            p.start()
            try:
                self.assertEqual(queue.get(timeout=2)["kind"], "info")
                until = time.monotonic() + 2
                while not p._idle and time.monotonic() < until:
                    time.sleep(0.005)
                self.assertTrue(p._idle)
                self.assertIsNone(p._transcriber)
                p._enqueue_segment("audio")
                self.assertEqual(queue.get(timeout=2)["src"], "wake")
                self.assertEqual(model.call_count, 2)
            finally:
                p.close()
