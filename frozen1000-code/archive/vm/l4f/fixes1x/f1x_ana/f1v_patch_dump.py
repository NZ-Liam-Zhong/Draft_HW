p="isaac_pack_f1vdbg.py"; s=open(p).read()
old="    # gate: the evaluator's own measures\n"
new=old+"""    import os as _os
    _dd = _os.environ.get("F1V_DUMP")
    if _dd:
        for _it in all_items:
            _dp = live.deformable_of(_it)
            if _dp is not None:
                np.save(f"{_dd}/item_{_it}.npy", np.asarray(live.deform_points(_dp), float))
        for _b, _Wb in W.items():
            np.save(f"{_dd}/bag_{_b}.npy", np.asarray(_Wb, float))
"""
assert s.count(old)==1; open(p,"w").write(s.replace(old,new)); print("patched")
