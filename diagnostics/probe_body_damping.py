# -*- coding: utf-8 -*-
"""读取 cart/pole 刚体的 Bullet 阻尼参数实际默认值。"""
import os
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

client = RemoteAPIClient()
sim = client.require("sim")
params = {
    "bullet_body_lineardamping": 6004,
    "bullet_body_angulardamping": 6005,
    "bullet_body_friction": 6003,
    "shapeintparam_respondable": None,
}
for alias in ("cart", "pole"):
    h = sim.getObject("/" + alias)
    print(alias + ":")
    for name, code in params.items():
        try:
            if code is None:
                val = sim.getObjectInt32Param(h, getattr(sim, name))
            else:
                val = sim.getObjectFloatParam(h, code)
            print("  %s = %r" % (name, val))
        except Exception as e:
            print("  %s -> %s" % (name, e))
