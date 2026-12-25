# SPDX-License-Identifier: MIT
import copy
from hashlib import sha256
from importlib import import_module
import unittest

c = import_module("ota-admission-contract")


def digest(name):
    return sha256(name.encode()).hexdigest()


def fixture(model, budget):
    trial, recovery = c._entry_names(model)
    card, esp = digest("card"), digest("esp")
    initial = {recovery: digest("previous"), f"{trial}+{budget}.conf": digest("next")}
    previous = initial
    boots = []
    for i in range(budget + 1):
        name = f"{trial}+{budget-i-1}-{i+1}.conf"
        final = i == budget
        after = previous if final else {recovery: initial[recovery], name: digest("next")}
        boots.append(dict(card=card, esp=esp, boot_id=digest(str(i)), before=previous.copy(),
                          after=after.copy(), selected=recovery if final else trial+".conf",
                          count_path=None if final else "\\loader\\entries\\"+name))
        previous = after
    return [model, *c.MODELS[model], card, esp, initial, boots]


class Sequence(unittest.TestCase):
    def test_all_budgets(self):
        for model in c.MODELS:
            for budget in (1, 2, 3):
                result = c.rollback_sequence(*fixture(model, budget))
                self.assertTrue(result["shape_matches"])
                for flag in ("physical_tested", "runtime_admitted", "ota_admitted"):
                    self.assertFalse(result[flag])

    def test_interrupted_or_mixed_boot(self):
        for model in c.MODELS:
            args = fixture(model, 3)
            for i in range(4):
                for field, value in (("before", {}), ("after", {}), ("card", digest("swap")),
                                     ("esp", digest("another")), ("selected", "foreign.conf"),
                                     ("count_path", "stale"), ("boot_id", digest(str((i+1)%4)))):
                    broken = copy.deepcopy(args)
                    broken[-1][i][field] = value
                    with self.subTest(model=model, boot=i, field=field):
                        with self.assertRaises(ValueError):
                            c.rollback_sequence(*broken)

    def test_detached_recovery_is_not_a_chain(self):
        for model in c.MODELS:
            args = fixture(model, 3)
            last = args[-1][-1]
            recovery = c._entry_names(model)[1]
            for field in ("before", "after"):
                last[field][recovery] = digest("unrelated recovery")
            c.exhausted_fallback(model, last["after"], recovery, None)
            with self.assertRaises(ValueError):
                c.rollback_sequence(*args)

    def test_skips_repeats_and_foreign_model(self):
        for model in c.MODELS:
            args = fixture(model, 3)
            for order in ((0, 2, 3), (0, 0, 3), (2, 1, 0, 3), (0, 1, 2)):
                with self.assertRaises(ValueError):
                    c.rollback_sequence(*args[:-1], [args[-1][i] for i in order])
            args[1] = next(v[0] for k, v in c.MODELS.items() if k != model)
            with self.assertRaises(ValueError):
                c.rollback_sequence(*args)


if __name__ == "__main__":
    unittest.main()
