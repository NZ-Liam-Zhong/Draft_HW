def edit(stage):
    from pxr import Sdf, UsdPhysics
    sc = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
    vals = {"gpuFoundLostAggregatePairsCapacity": 1 << 16, "gpuTotalAggregatePairsCapacity": 1 << 16,
            "gpuFoundLostPairsCapacity": 1 << 21, "gpuMaxRigidContactCount": 1 << 22, "gpuMaxRigidPatchCount": 1 << 19}
    for k, v in vals.items():
        sc.CreateAttribute("physxScene:" + k, Sdf.ValueTypeNames.UInt).Set(v)
    return vals
