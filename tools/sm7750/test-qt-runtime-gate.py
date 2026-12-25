# SPDX-License-Identifier: MIT
import copy
from pathlib import Path
import re
import runpy
import unittest


HERE = Path(__file__).resolve().parent
gate = runpy.run_path(str(HERE / "qt-runtime-gate.py"))
profile = runpy.run_path(str(HERE.parent / "duolite/qt6121-common-runtime/profile.py"))
helpers = runpy.run_path(str(HERE.parent / "duolite/qt6121-common-runtime/runtime-source-plan.py"))


def config(model="sm7750"):
    base = "\n".join([*(k + "=y" for k in ("BR2_aarch64", "BR2_DOWNLOAD_FORCE_CHECK_HASHES", *profile["BOARD"][model])), "# BR2_PACKAGE_QT6 is not set", ""])
    return profile["generate"](base, model)


def graph_fixture():
    sha = "a" * 64
    v = {"version": "1", "licenses": "MIT", "license_files": ["COPYING"], "dependencies": ["host-cmake"], "type": "target", "downloads": []}
    graph = {k: copy.deepcopy(v) for k in gate["ROOTS"]}
    graph["host-cmake"] = {**v, "dependencies": [], "type": "host"}
    graph["qt6base"].update(dl_dir="qt6base", downloads=[{"source": "fixture.tar.xz", "uris": ["https+https://source.example.org/releases"]}])
    packages = {name: {"version": x["version"], "licenses": x["licenses"], "license_files": x["license_files"],
                       "dependencies": x["dependencies"], "package_type": x["type"],
                       "downloads": ["qt6base/fixture.tar.xz"] if x["downloads"] else []} for name, x in graph.items()}
    plan = {"scope": "named common Qt runtime source plan only", "model": "sm7750", "roots": list(gate["ROOTS"]),
            "compile_approved": False, "distribution_approved": False, "packages": packages,
            "archives": {"qt6base/fixture.tar.xz": {"sha256": sha, "origins": graph["qt6base"]["downloads"][0]["uris"],
                          "matched_prior_base": False, "matched_prior_qt_actual": True}}}
    g = {"TOKEN": re.compile("[A-Za-z0-9_.-]+"), "hash_declarations": lambda *_: sha, "origin": lambda _: None}
    return plan, graph, g


class Tests(unittest.TestCase):
    def test_exact_profile_and_foreign_board(self):
        gate["verify_profile"](config(), profile)
        for c in (config("lite"), config().replace("BR2_PACKAGE_QT6BASE_WIDGETS=y", "# BR2_PACKAGE_QT6BASE_WIDGETS is not set"),
                  config().replace("# BR2_PACKAGE_WESTON is not set", "BR2_PACKAGE_WESTON=y"), config() + "BR2_LINUX_KERNEL=y\n"):
            with self.assertRaises(ValueError): gate["verify_profile"](c, profile)

    def test_exact_named_plan(self):
        p, graph, g = graph_fixture()
        self.assertEqual(gate["verify_graph"](p, graph, helpers, g, None, None), {"qt6base/fixture.tar.xz": "a"*64})

    def test_wrong_scope_model_or_arbitrary_goal(self):
        for key, bad in (("model", "lite"), ("roots", ["qt6base", "target-finalize"]), ("compile_approved", True)):
            p, graph, g = graph_fixture()
            p[key] = bad
            with self.assertRaises(ValueError): gate["verify_graph"](p, graph, helpers, g, None, None)

    def test_pin_cmake_and_previous_archive_identity(self):
        p, graph, g = graph_fixture()
        for row in graph.values(): row["dependencies"] = []
        with self.assertRaises(ValueError): gate["verify_graph"](p, graph, helpers, g, None, None)
        p, graph, g = graph_fixture()
        p["archives"]["qt6base/fixture.tar.xz"]["matched_prior_qt_actual"] = False
        with self.assertRaises(ValueError): gate["verify_graph"](p, graph, helpers, g, None, None)


if __name__ == "__main__": unittest.main()
