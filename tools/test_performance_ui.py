"""在独立 Qt 进程验证旧配置迁移、性能选项、运行数据和设置回读。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

import main
from app.settings_window import SettingsWindow

app = main.QApplication([])
cfg = main.YAML(typ="safe").load(main.DEFAULT_CONFIG)
cfg.pop("performance")
cfg["translator"].pop("strategy")
pipeline = main.Pipeline(cfg, lambda _: None)
pipeline._stats.record(asr_s=0.123)
chain = pipeline.get_translator()
chain._measure(chain.backends[0], ("en", "zh"), 0.25, True)
settings = SettingsWindow(cfg, performance_provider=pipeline.performance_status)
settings.show()
settings.sidebar.setCurrentRow(6)
app.processEvents()
settings._refresh_performance()
assert "123 ms" in settings.perf_summary.text()
assert "250 ms" in settings.perf_rows.text() and "100%" in settings.perf_rows.text()
assert settings.strategy.currentData() == "custom"
assert not any(c.isChecked() for c in settings.perf_checks.values())
settings.strategy.setCurrentIndex(settings.strategy.findData("free"))
settings.combo_engine.setCurrentIndex(settings.combo_engine.findData("hybrid"))
for c in settings.perf_checks.values():
    c.setChecked(True)
settings.idle_minutes.setValue(5)
settings._on_apply()
settings.close()
again = SettingsWindow(cfg)
assert again.strategy.currentData() == "free"
assert again.combo_engine.currentData() == "hybrid"
assert all(c.isChecked() for c in again.perf_checks.values())
assert again.idle_minutes.value() == 5
assert cfg["translator"]["order"] == ["youdao_web", "nllb", "mymemory"]
again.close()
pipeline.close()
print("PERFORMANCE_UI_OK")
