"""Point uv.lock's files.pythonhosted.org links at a PyPI mirror, but only for files the mirror has.

Mirrors (Tsinghua) skip some large wheels; those keep their original link and go through the proxy.
The paths are identical and uv still checks every file against the lock's sha256, so the result is
the same set of files. Only wheels for this platform (Linux x86_64 / pure Python, cp312) are checked.

    python mirror_lock.py uv.lock https://pypi.tuna.tsinghua.edu.cn [--local DIR URL]

``--local DIR URL``: a wheel the mirror lacks but that was carried in by hand (downloaded on the laptop,
checked against the lock's sha256, copied to DIR) is fetched from URL (a loopback http server over DIR).
"""

import os

import concurrent.futures as cf
import re
import sys
import urllib.error
import urllib.request

ORIGIN = "https://files.pythonhosted.org/"


def wanted(url: str) -> bool:
    name = url.rsplit("/", 1)[-1]
    if name.endswith((".tar.gz", ".zip")):
        return True
    if not name.endswith(".whl"):
        return False
    py, abi, plat = name[:-4].split("-")[-3:]
    py_ok = any(t in py for t in ("py3", "cp312", "py2.py3")) or abi == "abi3"
    plat_ok = plat == "any" or ("linux" in plat and "x86_64" in plat)
    return py_ok and plat_ok


def exists(url: str) -> bool:
    req = urllib.request.Request(url, method="HEAD")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=20) as r:
            return r.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def main(lock: str, mirror: str, local_dir: str = "", local_url: str = "") -> None:
    text = open(lock).read()
    urls = sorted({u for u in re.findall(r'https://files\.pythonhosted\.org/[^"]+', text) if wanted(u)})
    mirror = mirror.rstrip("/") + "/"
    with cf.ThreadPoolExecutor(48) as pool:
        ok = dict(zip(urls, pool.map(lambda u: exists(u.replace(ORIGIN, mirror)), urls)))
    for u, good in ok.items():
        if good:
            text = text.replace(u, u.replace(ORIGIN, mirror))
    open(lock, "w").write(text)
    carried = []
    for u, good in ok.items():
        name = u.rsplit("/", 1)[-1]
        if not good and local_dir and os.path.exists(os.path.join(local_dir, name)):
            text = text.replace(u, local_url.rstrip("/") + "/" + name)
            carried.append(name)
    open(lock, "w").write(text)
    print(f"mirror_lock: carried in by hand: {carried}")
    missing = [u.rsplit("/", 1)[-1] for u, g in ok.items() if not g and u.rsplit("/", 1)[-1] not in carried]
    print(f"mirror_lock: {len(urls) - len(missing)}/{len(urls)} files from {mirror}; via proxy: {missing}")


if __name__ == "__main__":
    args = sys.argv[1:]
    local = args[args.index("--local") + 1 : args.index("--local") + 3] if "--local" in args else ["", ""]
    main(args[0], args[1], *local)
