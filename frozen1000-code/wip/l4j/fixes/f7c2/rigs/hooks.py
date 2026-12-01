"""env-driven engine knobs for f7c2 rigs (diagnostic only)."""
import os
import superdex.physics as _sp
_orig_csa = _sp.experimental.create_shell_actor
def _csa(scene_, params):
    if os.environ.get("HM_SHELL_CET"): params.contact_element_type = getattr(_sp.ActorBoundaryElementType, os.environ["HM_SHELL_CET"])
    return _orig_csa(scene_, params)
_sp.experimental.create_shell_actor = _csa
