# -*- coding: utf-8 -*-
"""在线更新：查询 GitHub 最新发布、镜像加速下载、替换当前 EXE。

界面只展示版本号、更新说明和下载进度，不暴露任何下载地址。
"""

import json
import os
import re
import shutil
import sys
import time
import urllib.request

UPDATE_REPO = "lml1971/MaogeGuess"
UPDATE_ASSET = "MaogeGuess.exe"
RELEASE_TAG_PREFIX = "maoge-guess-v"
SOURCE_PATH = "scanner/__init__.py"
# 加速镜像前缀直接拼在 GitHub 地址前，挨个尝试，最后回退 GitHub 直连。
MIRROR_PREFIXES = (
    "https://gh-proxy.com/",
    "https://ghfast.top/",
    "https://ghproxy.net/",
)
USER_AGENT = "MaogeGuess-Updater"


def version_tuple(text):
    """把 v2.2.0 / maoge-guess-v2.2.0 解析成可比较的数字元组。"""
    numbers = re.findall(r"\d+", str(text))
    return tuple(int(n) for n in numbers) or (0,)


def mask_urls(text):
    """把文本里的网址替换掉，保证界面不出现下载地址。"""
    return re.sub(r"https?://\S+", "更新通道", str(text))


def _http_get(url, timeout=8, limit=2 * 1024 * 1024):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(limit)


def _release_from_api():
    """GitHub API：可拿到版本号、更新说明和资产地址。"""
    data = json.loads(_http_get(
        "https://api.github.com/repos/%s/releases?per_page=30" % UPDATE_REPO,
        timeout=8).decode("utf-8", "replace"))
    best = None
    for release in data if isinstance(data, list) else []:
        tag = release.get("tag_name") or ""
        if not tag.startswith(RELEASE_TAG_PREFIX):
            continue
        asset = next((a for a in release.get("assets") or []
                      if a.get("name") == UPDATE_ASSET), None)
        if not asset or not asset.get("browser_download_url"):
            continue
        info = {
            "tag": tag,
            "display": "v" + tag[len(RELEASE_TAG_PREFIX):],
            "version": version_tuple(tag),
            "url": asset["browser_download_url"],
            "notes": release.get("body") or "",
        }
        if best is None or info["version"] > best["version"]:
            best = info
    if best:
        return best
    raise RuntimeError("未找到可用的盲猜发布包")


def _release_from_cdn():
    """API 不可达时，用国内可访问的 CDN/镜像读取源码里的版本号。"""
    errors = []
    candidates = (
        "https://cdn.jsdelivr.net/gh/%s@main/%s" % (UPDATE_REPO, SOURCE_PATH),
        "https://gh-proxy.com/https://raw.githubusercontent.com/%s/main/%s"
        % (UPDATE_REPO, SOURCE_PATH),
        "https://ghfast.top/https://raw.githubusercontent.com/%s/main/%s"
        % (UPDATE_REPO, SOURCE_PATH),
    )
    for url in candidates:
        try:
            text = _http_get(url, timeout=8).decode("utf-8", "replace")
            match = re.search(r'__version__\s*=\s*"([\d.]+)"', text)
            if not match:
                raise RuntimeError("未找到版本号")
            version = match.group(1)
            tag = RELEASE_TAG_PREFIX + version
            return {
                "tag": tag,
                "display": "v" + version,
                "version": version_tuple(version),
                "url": "https://github.com/%s/releases/download/%s/%s"
                       % (UPDATE_REPO, tag, UPDATE_ASSET),
                "notes": "",
            }
        except Exception as exc:  # noqa: BLE001 - 挨个通道重试
            errors.append(str(exc))
    raise RuntimeError(errors[-1] if errors else "更新服务器不可用")


def latest_release_info():
    """返回最新版本信息；API 失败时自动走 CDN 加速通道。"""
    errors = []
    for fetch in (_release_from_api, _release_from_cdn):
        try:
            return fetch()
        except Exception as exc:  # noqa: BLE001 - API 挂了就换 CDN
            errors.append(str(exc))
    raise RuntimeError("；".join(errors[-2:]))


def download_with_accel(url, dest, on_progress=None, cancel=None):
    """依次尝试加速镜像与 GitHub 直连，按块回调 (已下载, 总大小, 速度 B/s)。"""
    dest = os.path.abspath(dest)
    folder = os.path.dirname(dest)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    temp = dest + ".part"
    candidates = [prefix + url for prefix in MIRROR_PREFIXES] + [url]
    errors = []
    for candidate in candidates:
        if cancel is not None and cancel.is_set():
            raise RuntimeError("已取消下载")
        try:
            request = urllib.request.Request(candidate, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=20) as response:
                try:
                    total = int(response.headers.get("Content-Length") or 0)
                except (TypeError, ValueError):
                    total = 0
                written = 0
                started = last = time.monotonic()
                with open(temp, "wb") as handle:
                    while True:
                        if cancel is not None and cancel.is_set():
                            raise RuntimeError("已取消下载")
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        handle.write(chunk)
                        written += len(chunk)
                        now = time.monotonic()
                        if on_progress and now - last >= 0.25:
                            on_progress(written, total, written / max(0.001, now - started))
                            last = now
                if on_progress:
                    on_progress(written, total,
                                written / max(0.001, time.monotonic() - started))
            with open(temp, "rb") as handle:
                magic = handle.read(2)
            if magic != b"MZ" or written < 512 * 1024:
                raise RuntimeError("下载内容不是有效的程序文件")
            os.replace(temp, dest)
            return candidate
        except Exception as exc:  # noqa: BLE001 - 换下一个镜像
            errors.append(str(exc))
            try:
                os.remove(temp)
            except OSError:
                pass
    raise RuntimeError("下载失败：" + "；".join(errors[-2:]))


def user_data_dir():
    """更新文件放到用户目录，避免程序所在目录没有写权限。"""
    base = os.environ.get("LOCALAPPDATA")
    root = base if base else os.path.join(os.path.expanduser("~"), ".maoge-guess")
    path = os.path.join(root, "MaogeGuess")
    try:
        os.makedirs(path)
    except OSError:
        pass
    return path


def cleanup_old_exe():
    """启动时清掉在线更新替换下来的旧 EXE，失败不影响使用。"""
    if os.name != "nt" or not getattr(sys, "frozen", False):
        return
    folder = os.path.dirname(sys.executable)
    try:
        names = os.listdir(folder)
    except OSError:
        return
    for name in names:
        if name.lower().endswith(".old.exe"):
            for _ in range(3):
                try:
                    os.remove(os.path.join(folder, name))
                    break
                except OSError:
                    time.sleep(0.5)


def replace_running_exe(new_path):
    """用下载好的新版替换当前 EXE，返回可启动的新 EXE 路径。

    Windows 允许给运行中的 EXE 改名：先把旧版让出文件名，再把新版放到原位。
    """
    if not (getattr(sys, "frozen", False) and os.name == "nt"):
        raise RuntimeError("当前不是 Windows 打包环境")
    exe = os.path.abspath(sys.executable)
    staged = os.path.splitext(exe)[0] + ".old.exe"
    if os.path.exists(staged):
        os.remove(staged)
    os.rename(exe, staged)
    try:
        shutil.move(new_path, exe)
    except OSError:
        os.replace(staged, exe)
        raise
    return exe
