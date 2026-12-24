"""翻译后端工厂与故障回退链（带熔断：失败的后端冷却一段时间不再重试）。"""

import logging
import threading
import time
from collections import Counter, OrderedDict, deque
from concurrent.futures import Future

from .glossary import parse

from .base import Translator, TranslationTextError
from .google_web import GoogleWebTranslator
from .index_api import IndexApiTranslator
from .llm_api import LlmApiTranslator
from .mymemory import MyMemoryTranslator
from .nllb import NllbTranslator
from .youdao_web import YoudaoWebTranslator

log = logging.getLogger("subtitle.translator")

# 失败后的冷却阶梯（秒）：连续失败越多等越久，成功即清零。
# 一次性封 60 秒在实时字幕里代价太大——实测有道免费接口按 1 次/秒 的节奏打，
# 第 7 次就返回 411(请求频率过快)，静默 65 秒才恢复；也就是说一刀切 60 秒会让
# 恢复后的第一次抖动又把后端封印一分钟。阶梯退避既让网络抖动 5 秒后就能重试，
# 又能对真正的限流逐步拉开距离、不再反复去撞。
COOLDOWN_LADDER_S = (5, 20, 60)
COOLDOWN_S = COOLDOWN_LADDER_S[-1]  # 冷却上限（单次失败的最长等待）


def build_chain(cfg):
    """按 config 中的顺序构建后端列表，排在前面的优先，失败自动回退下一个。"""
    backends = []
    strategy = cfg.get("strategy", "custom")
    for name in dict.fromkeys(cfg.get("order", ["youdao_web", "nllb", "mymemory"])):
        if strategy == "free" and name == "llm_api":
            continue
        try:
            if name == "youdao_web":
                backends.append(YoudaoWebTranslator())
            elif name == "index_api":
                backends.append(IndexApiTranslator(glossary=cfg.get("glossary")))
            elif name == "mymemory":
                backends.append(MyMemoryTranslator())
            elif name == "google_web":
                backends.append(GoogleWebTranslator())
            elif name == "nllb":
                backends.append(NllbTranslator(device=cfg.get("nllb_device", "cpu")))
            elif name == "llm_api":
                llm = dict(cfg.get("llm_api") or {})
                if llm.get("api_key"):
                    # 术语表挂在 translator 下（识别提示词与设置页都用同一份），
                    # 用 setdefault 传进去：用户真写进 llm_api 里也照收，且不会撞关键字
                    llm.setdefault("glossary", cfg.get("glossary"))
                    backends.append(LlmApiTranslator(**llm))
                else:
                    log.warning("llm_api 未配置 api_key，跳过")
        except Exception as e:
            log.warning("翻译后端 %s 初始化失败: %s", name, e)
    if not backends:
        raise RuntimeError("没有可用的翻译后端")
    return FallbackTranslator(backends, strategy, cfg.get("glossary"))


class FallbackTranslator(Translator):
    name = "fallback"

    # 会话级结果缓存的容量（条）。实时字幕里同一条文本反复出现的概率很高
    # （短句、重复台词、滚动区回退），命中一次就省一次在线请求（规划 §2.2 a）
    CACHE_SIZE = 256

    def __init__(self, backends, strategy="custom", glossary=None):
        self.strategy = strategy
        self.backends = [b for b in backends if strategy != "free" or b.name != "llm_api"]
        self._terms = tuple(src.casefold() for src, _ in parse(glossary))
        self._recent = {b: deque(maxlen=30) for b in self.backends}
        self._inflight = {}
        self._saved = 0
        self._health_lock = threading.Lock()
        self._failed_at = {}  # backend -> 上次失败时间戳
        self._fail_count = {}  # backend -> 连续失败次数（决定冷却阶梯长度）
        self._cache = OrderedDict()  # (文本, 源语言, 目标语言, 后端名) -> 译文（LRU）
        self._cache_lock = threading.Lock()
        self._used = Counter()  # 本窗口内各后端成功翻译次数（流水线日志统计，见 take_usage）
        self._used_lock = threading.Lock()

    # ---- 冷却（熔断）----

    def _cooldown_s(self, backend):
        n = self._fail_count.get(backend, 1)
        return COOLDOWN_LADDER_S[min(n, len(COOLDOWN_LADDER_S)) - 1]

    def _cooling(self, backend, now):
        with self._health_lock:
            return backend in self._failed_at and now - self._failed_at[backend] < self._cooldown_s(backend)

    def _mark_failed(self, backend, now):
        with self._health_lock:
            self._fail_count[backend] = self._fail_count.get(backend, 0) + 1
            self._failed_at[backend] = now
            return self._cooldown_s(backend)

    def _mark_ok(self, backend, started=None):
        with self._health_lock:
            # 较旧的在途请求成功，不撤销另一线程刚触发的冷却。
            if started is not None and self._failed_at.get(backend, 0) > started:
                return
            self._fail_count.pop(backend, None)
            self._failed_at.pop(backend, None)

    def _measure(self, backend, pair, elapsed, success):
        with self._health_lock:
            self._recent[backend].append((pair, elapsed, success, time.monotonic()))

    def metrics(self):
        with self._health_lock:
            rows = []
            for b, history in self._recent.items():
                size = len(history)
                remaining = self._failed_at.get(b, 0) + self._cooldown_s(b) - time.time()
                rows.append(dict(name=b.name, samples=size, cooldown=max(0, remaining),
                                 ms=round(1000 * sum(x[1] for x in history) / size) if size else None,
                                 success=sum(x[2] for x in history) / size if size else None))
        with self._cache_lock:
            return rows, self._saved

    def _rank(self, backends, text, pair, partial):
        if self.strategy not in ("speed", "quality", "free"):
            return backends
        folded = text.casefold()
        term = any(word in folded for word in self._terms)
        # 仅根据实际请求学习，不发送探测文本。过期样本恢复初始权重。
        now = time.monotonic()

        def score(b):
            rows = [r for r in self._recent[b] if now - r[3] < 180]
            same = [r for r in rows if r[0] == pair]
            rows = same or rows
            latency = sum(r[1] for r in rows) / len(rows) if rows else 0.65
            failure = sum(not r[2] for r in rows) / max(1, len(rows))
            llm = b.name in ("llm_api", "index_api")
            penalty = 0.0
            if b.name == "youdao_web" and "zh" not in pair:
                penalty += 2
            if self.strategy == "quality":
                penalty += {"llm_api": 0, "index_api": 0.15, "google_web": 1.2,
                            "youdao_web": 1.3, "nllb": 1.5}.get(b.name, 1.6)
                if term and llm:
                    penalty -= 1
                latency *= 0.35 if not partial else 0.65
            elif not rows:
                penalty += min(getattr(b, "partial_rank", 50), 50) / 100
            return latency + 3 * failure + penalty

        with self._health_lock:
            return sorted(backends, key=score)

    def take_usage(self):
        """取走并清零"各后端成功翻译次数"（流水线日志用来回答"现在到底谁在翻"）。

        取走而不是只读：这样日志里的数字是"这一段时间内"的分布，不是开机以来的总量。"""
        with self._used_lock:
            used, self._used = self._used, Counter()
        return used

    def _cache_get(self, key):
        with self._cache_lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                self._saved += 1
                return self._cache[key]
        return None

    def _cache_put(self, key, value):
        with self._cache_lock:
            self._cache[key] = value
            self._cache.move_to_end(key)
            while len(self._cache) > self.CACHE_SIZE:
                self._cache.popitem(last=False)

    def release_local(self):
        for backend in self.backends:
            if isinstance(backend, NllbTranslator):
                backend.release()

    def warm_cached(self):
        if self.backends and isinstance(self.backends[0], NllbTranslator):
            self.backends[0].warm_cached()

    def translate(self, text, src_lang, target="zh", on_delta=None, *, cancelled=None):
        """整句翻译（段落定稿用）：按配置顺序走完整后端链，质量优先。

        on_delta(累计译文) 非 None 时，支持流式的后端会逐段回调（观感更实时）。"""
        return self._run(self.backends, text, src_lang, target, on_delta, cancelled=cancelled)

    def translate_fast(self, text, src_lang, target="zh", *, cancelled=None):
        """实时快照用：按"跟手优先"重排后端，并且走 translate_partial。

        顺序 = 登记过 partial_rank 的后端按实测快慢排（有道 0.08 秒且免费 → Google →
        大模型几百毫秒），其余后端**保持用户配置的顺序**跟在后面（见 base.partial_rank）。
        没配大模型 key 的用户链子里本来就没有它，这里自然不受影响。
        大模型这一次不记上下文，也不会按整句的超时去等（半句话喂进历史会污染后面的整句译文）。
        全是慢后端时退回完整顺序，保证快照至少有译文。"""
        fast = sorted((b for b in self.backends if getattr(b, "partial_ok", True)),
                      key=lambda b: getattr(b, "partial_rank", 50))
        return self._run(fast or self.backends, text, src_lang, target, None, partial=True,
                         cancelled=cancelled)

    def _run(self, backends, text, src_lang, target, on_delta, partial=False, cancelled=None):
        """在给定的后端顺序上跑一遍回退链。"""
        if src_lang and src_lang == target:
            return text  # 源语言与目标语言相同，无需翻译
        pair = (src_lang or "", target)
        backends = self._rank(backends, text, pair, partial)
        now = time.time()
        last_err = None
        # 缓存只在“首选后端（第一个没在冷却的）”上生效：同一句原文交给别的后端
        # 翻出来可能不一样，混着用会让重复出现的句子前后不一致
        first = next((b for b in backends if not self._cooling(b, now)), None)
        if first is not None and not getattr(first, "context_sensitive", False):
            hit = self._cache_get((text, src_lang or "", target, first.name))
            if hit is not None:
                if on_delta is not None:
                    on_delta(hit)  # 流式调用方也按“一次到齐”的语义收到译文
                log.debug("翻译缓存命中（%s）: %s", first.name, text)
                return hit
        for backend in backends:
            if cancelled and cancelled():
                return None
            if self._cooling(backend, time.time()):
                continue
            # 同一无上下文后端的相同文本只发一次，失败也只统计一次。
            # 不合并带上下文或流式请求，避免丢失增量回调和串用对话历史。
            shared = (not getattr(backend, "context_sensitive", False)
                      and not getattr(backend, "supports_stream", False))
            key = (text, *pair, backend.name)
            future = None
            if shared:
                with self._cache_lock:
                    if backend is first and key in self._cache:
                        self._saved += 1
                        return self._cache[key]
                    owner = key not in self._inflight
                    if owner:
                        self._inflight[key] = Future()
                    future = self._inflight[key]
                    if not owner:
                        self._saved += 1
                if not owner:
                    try:
                        result = future.result()
                    except Exception as exc:
                        last_err = exc
                        continue
                    if on_delta:
                        on_delta(result)
                    return result
            started = time.monotonic()
            ok = False
            try:
                result = self._call(backend, text, src_lang, target, on_delta, partial)
                if not result or not str(result).strip():
                    raise TranslationTextError("%s 返回空结果" % backend.name)
                if backend is first and not getattr(backend, "context_sensitive", False):
                    self._cache_put(key, result)
                self._mark_ok(backend, now)
                self._count_use(backend.name)
                ok = True
                if future:
                    future.set_result(result)
                return result
            except TranslationTextError as e:
                last_err = e
            except Exception as e:
                cd = self._mark_failed(backend, time.time())
                log.warning("翻译后端 %s 失败（冷却 %ds）: %s", backend.name, cd, e)
                last_err = e
            finally:
                self._measure(backend, pair, time.monotonic() - started, ok)
                if future:
                    if not ok:
                        future.set_exception(last_err or RuntimeError("翻译中断"))
                    with self._cache_lock:
                        self._inflight.pop(key, None)
        if last_err is None:
            raise RuntimeError("翻译后端均在冷却中")
        raise last_err

    def _count_use(self, name):
        with self._used_lock:
            self._used[name] += 1

    @staticmethod
    def _call(backend, text, src_lang, target, on_delta, partial=False):
        """选调用入口：快照走 translate_partial（后端可区别对待），
        整句才用流式（快照没有回调，半句话逐字上屏只会闪）。"""
        if partial:
            return backend.translate_partial(text, src_lang, target)
        if on_delta is not None and getattr(backend, "supports_stream", False):
            return backend.translate(text, src_lang, target, on_delta=on_delta)
        return backend.translate(text, src_lang, target)

    def close(self):
        """关闭所有后端连接（设置页改配置重建翻译链、程序退出时调用）。"""
        for backend in self.backends:
            try:
                backend.close()
            except Exception:
                log.warning("关闭翻译后端 %s 失败", backend.name, exc_info=True)
