"""每次监听独立调度字幕。识别线程只提交文本，绝不等待网络。"""

import logging
import threading
import time
from collections import deque
from dataclasses import dataclass

from .i18n import tr
from .live_caption import LiveCaptionState

log = logging.getLogger("subtitle")


@dataclass(frozen=True)
class Caption:
    seq: int
    sentence: int
    text: str
    lang: str
    partial: bool
    started: float
    queued: float


class CaptionDispatch:
    """快照只保留最新一条。定稿单独串行翻译，维持上下文和句子顺序。"""

    # 短时密集对白尽量翻全。持续过载时按等待时间追赶，最后一句始终翻译。
    MAX_WAIT_S = 1.5
    MAX_PENDING = 6

    def __init__(self, cfg, translator, emit, stats):
        self.token = object()
        self._translator = translator
        self._emit = emit
        self._stats = stats
        self._source_only = (cfg.get("subtitle") or {}).get("display_mode") == "src"
        self._target = (cfg.get("language") or {}).get("target", "zh")
        llm = (cfg.get("translator") or {}).get("llm_api") or {}
        self._stream = llm.get("stream", True)
        order = (cfg.get("translator") or {}).get("order") or []
        self._warm_local = bool(order and order[0] == "nllb")
        self._ready = threading.Condition()
        self._closed = False
        self._seq = self._sentence = 0
        self._latest = None
        self._finals = deque(maxlen=self.MAX_PENDING)
        self._previews = deque(maxlen=1)
        if not self._source_only:
            for partial in (True, False):
                threading.Thread(target=self._run, args=(partial,), daemon=True,
                                 name="preview" if partial else "translation").start()

    def close(self):
        # 请求可能还在网络层等响应。立即作废，停止监听无需 join 网络线程。
        with self._ready:
            self._closed = True
            self._previews.clear()
            self._finals.clear()
            self._ready.notify_all()

    def submit(self, text, lang, partial, started):
        with self._ready:
            if self._closed:
                return
            self._seq += 1
            item = Caption(self._seq, self._sentence, text, lang, partial, started, time.monotonic())
            self._latest = item
            if not partial:
                self._sentence += 1
                self._previews.clear()
            if not text:
                return
            # 先投递原文，Qt 收到翻译时一定能找到对应记录。
            self._send(item, "source", pending=not self._source_only)
            if self._source_only:
                self._stats.record(item_s=time.monotonic() - started)
                return
            queue = self._previews if partial else self._finals
            if len(queue) == queue.maxlen:
                self._stats.record_drop("快照翻译" if partial else "定稿翻译")
                if not partial:
                    # 原文已进记录，过载时仅放弃最早尚未开始的翻译。
                    self._send(queue[0], "skipped")
            queue.append(item)
            self._ready.notify_all()

    def _send(self, item, kind, **data):
        with self._ready:
            if self._closed:
                return
            if kind == "stream" and item.seq != self._seq:
                return
            if kind == "live" and item.seq != self._seq:
                # 后端比快照间隔慢时，仍可显示同句未被修订的前缀译文。
                # 保留最新原文，禁止旧句、已定稿或改写过的快照回滚。
                latest = self._latest
                if (not latest.partial or latest.sentence != item.sentence
                        or latest.lang != item.lang or not latest.text.startswith(item.text)):
                    return
                item = latest
                data["src_tail"] = latest.text[len(data["src_stable"]):].strip()
            self._emit(dict(token=self.token, seq=item.seq, sentence=item.sentence,
                            kind=kind, src=item.text, partial=item.partial, **data))

    def _run(self, partial):
        queue = self._previews if partial else self._finals
        live = LiveCaptionState(self._fast_translate)
        region = None
        if not partial and self._warm_local:
            try:
                self._translator().warm_cached()
            except Exception:
                log.warning("离线翻译预热失败，首句按正常顺序重试", exc_info=True)
        while True:
            with self._ready:
                self._ready.wait_for(lambda: self._closed or queue)
                if self._closed:
                    return
                item = queue.popleft()
                while not partial and queue and time.monotonic() - item.queued > self.MAX_WAIT_S:
                    self._stats.record_drop("定稿翻译")
                    self._send(item, "skipped")
                    item = queue.popleft()
            try:
                if partial:
                    key = (item.sentence, item.lang)
                    if region != key:
                        live.reset()
                        region = key
                    payload = live.update(item.text, item.lang)
                    self._send(item, **payload)
                else:
                    self._translate_final(item)
            except Exception:
                log.exception("字幕处理失败")
            finally:
                elapsed = time.monotonic() - item.started
                self._stats.record(item_s=elapsed)
                self._stats.translated(partial, elapsed)

    def _fast_translate(self, text, lang):
        return self._translator().translate_fast(text, lang, self._target,
                                                 cancelled=lambda: self._closed)

    def _translate_final(self, item):
        last = None
        emitted = None

        def delta(acc):
            nonlocal last, emitted
            now = time.monotonic()
            # 首字立即上屏，后续合并高频回调。final 总会送出完整译文。
            if acc != emitted and (last is None or now - last >= 0.033):
                self._send(item, "stream", zh=acc)
                last, emitted = now, acc

        try:
            zh = self._translator().translate(item.text, item.lang, self._target,
                                              on_delta=delta if self._stream else None,
                                              cancelled=lambda: self._closed)
        except Exception as exc:
            log.warning("翻译整体失败，先显示原文: %s", exc)
            zh = None
        self._send(item, "final", zh=zh or tr("…翻译服务暂时不可用…"))
