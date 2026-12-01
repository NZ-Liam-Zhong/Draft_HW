import os

# usd-core's UsdPhysics parser (LoadUsdPhysicsFromRange, used by Newton's add_usd) intermittently corrupts the heap and
# aborts when it runs multithreaded over an asset with hundreds of collision shapes (seen: a 360-box table). One worker
# thread makes it deterministic. Must be set before pxr is first imported.
os.environ.setdefault("PXR_WORK_THREAD_LIMIT", "1")

from .usd_export import ExportOptions, export_sim  # noqa: E402,F401
