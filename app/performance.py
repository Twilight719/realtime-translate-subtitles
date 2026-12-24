"""识别引擎选择和语言锁定。无模型依赖，便于独立测试。"""

import logging
import time

log = logging.getLogger("subtitle")
FAST_LANGUAGES = {"zh", "en", "ja", "ko", "yue"}


class LanguageLock:
    """连续三个定稿达成一致才锁快照，整句保持自动检测以发现换语种。"""

    def __init__(self):
        self.last = None
        self.count = 0
        self.updated = 0.0

    def observe(self, lang):
        self.count = self.count + 1 if self.last == lang and self.fresh else 1
        self.updated = time.monotonic()
        self.last = lang

    @property
    def fresh(self):
        return time.monotonic() - self.updated < 30

    @property
    def locked(self):
        return self.last if self.count >= 3 and self.fresh else None


class HybridRecognizer:
    """Whisper 定稿。只有明确支持的语言才用 SenseVoice 快照。"""

    def __init__(self, precise, fast):
        self.precise = precise
        self.fast = fast

    def recognize(self, audio, language, prompt, partial, detected):
        hint = language or detected
        if partial and hint in FAST_LANGUAGES and self.fast is not None:
            try:
                text, lang = self.fast.transcribe(audio, language=hint)
                if text and lang == hint:
                    return text, lang
            except Exception:
                self.fast = None
                log.warning("极速识别异常，本轮回退 Whisper", exc_info=True)
        return self.precise.transcribe(audio, language=language, prompt=prompt)


def model_options(cfg):
    options = dict(cfg.get("whisper") or {})
    if (cfg.get("performance") or {}).get("low_vram") and options.get("device") == "cuda":
        if options.get("compute_type") == "float16":
            options["compute_type"] = "int8_float16"
    return options
