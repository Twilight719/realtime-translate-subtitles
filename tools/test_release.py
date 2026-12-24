"""解压并启动两个最终 ZIP。可选 --model 指向本机 Whisper 模型目录。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from package_release import EXE_NAME, FLAVOR_NAME, TOP_DIR, compute_files, sha256_file


def verify_manifest(root, tag, flavor, commit):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    marker = json.loads((root / FLAVOR_NAME).read_text(encoding="utf-8"))
    expected = dict(flavor=flavor, version=tag.removeprefix("v"), commit=commit)
    if marker != expected or any(manifest.get(k) != v for k, v in expected.items()):
        raise RuntimeError(f"{flavor}: wrong version, commit or flavor")
    # compute_files 特意跳过两份元数据。write_meta 会另加 flavor.json 的哈希。
    actual = compute_files(root)
    actual[FLAVOR_NAME] = sha256_file(root / FLAVOR_NAME)
    files = manifest["files"]
    diff = sorted(k for k in files.keys() | actual.keys() if files.get(k) != actual.get(k))
    if diff:
        raise RuntimeError(f"{flavor}: manifest mismatch: {diff[:10]}")
    return marker["version"]


def check(archive, tag, flavor, commit, model):
    with tempfile.TemporaryDirectory(prefix="rts_verify_") as tmp:
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
        root = Path(tmp) / TOP_DIR
        version = verify_manifest(root, tag, flavor, commit)
        env = dict(os.environ, QT_QPA_PLATFORM="windows", HF_HUB_OFFLINE="1",
                   RTS_SMOKE_MODEL=str(model or ""))
        for key in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "PYTHONPATH", "PYTHONHOME"):
            env.pop(key, None)
        log = root / "app.log"
        expected = f"SMOKE_OK {version} {flavor} windows inference={bool(model)}"
        # 冷启动和再次启动都必须返回成功，且日志须确认设置窗口已渲染。
        for attempt in (1, 2):
            result = subprocess.run([str(root / EXE_NAME), "--smoke-test"], cwd=root, env=env,
                                    timeout=120, creationflags=subprocess.CREATE_NO_WINDOW)
            output = log.read_text(encoding="utf-8") if log.exists() else ""
            if result.returncode or output.count(expected) != attempt:
                raise RuntimeError(f"{flavor} start {attempt} failed ({result.returncode})\n{output[-2000:]}")
        print(f"{expected} x2 sha256={sha256_file(archive)}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--out", type=Path, default=Path("."))
    parser.add_argument("--model", type=Path)
    args = parser.parse_args()
    if args.model and not (args.model / "model.bin").is_file():
        parser.error("Missing local Whisper model.bin")
    for flavor, suffix in (("cpu", ""), ("cuda", "-cuda")):
        archive = args.out / f"realtime-translate-subtitles-{args.tag}-windows-x64{suffix}.zip"
        check(archive, args.tag, flavor, args.commit, args.model.resolve() if args.model else None)
