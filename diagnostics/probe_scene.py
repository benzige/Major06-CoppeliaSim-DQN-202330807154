"""读取当前 CoppeliaSim 场景的版本、场景路径与对象/关节详细配置。"""
from coppeliasim_zmqremoteapi_client import RemoteAPIClient


def main():
    client = RemoteAPIClient()
    sim = client.require("sim")

    print("=== 版本 ===")
    print("Param APIs =", [a for a in dir(sim) if "Param" in a and "get" in a.lower()][:30])
    for attr in ("intparam_program_full_version", "intparam_program_version", "intparam_compilation_version"):
        for fn in ("getIntegerParam", "getInt32Param", "getIntParam"):
            try:
                print(attr, "via", fn, "=", getattr(sim, fn)(getattr(sim, attr)))
                break
            except Exception:
                continue
    for attr in ("stringparam_scene_name", "stringparam_scene_path", "stringparam_scene_path_and_name"):
        try:
            print(attr, "=", repr(sim.getStringParam(getattr(sim, attr))))
        except Exception as e:
            print(attr, "ERR", e)

    print("=== 对象 ===")
    try:
        handles = sim.getObjectsInTree(sim.handle_scene, sim.handle_all, 0)
    except Exception as e:
        print("getObjectsInTree ERR", e)
        return

    for h in handles:
        name = sim.getObjectName(h)
        if name.startswith("Default") or "Camera" in name:
            continue
        info = [f"{name}  handle={h}"]
        try:
            info.append(f"type={sim.getObjectType(h)}")
        except Exception:
            pass
        try:
            info.append(f"pos={tuple(round(v, 3) for v in sim.getObjectPosition(h, -1))}")
        except Exception:
            pass
        print(" | ".join(info))

        # 关节细节
        try:
            jt = sim.getJointType(h)
            jm, _ = sim.getJointMode(h)
            jp = sim.getJointPosition(h)
            print(f"    joint: type={jt} mode={jm} pos={round(jp, 4)}")
        except Exception:
            pass

    print("=== 仿真状态 ===", sim.getSimulationState())


if __name__ == "__main__":
    main()
