import json
ids = json.load(open("results/pilot-mac-q15b/problems.json"))
excl = ["HumanEval/32"] + ids
lines = ["# Held-out confirmation run (pre-registered 2026-11-30; see LAB_NOTEBOOK).",
         "# Same settings as the pilot; excludes HumanEval/32 and the 40 pilot problems",
         "# (results/pilot-mac-q15b/problems.json), leaving 123 unseen problems.",
         "#   export VERIFIER_CONFIG=configs/heldout_local.toml",
         'extends = "pilot_local.toml"', "", "[corpus]",
         "exclude = [", *[f'  "{i}",' for i in excl], "]", ""]
open("configs/heldout_local.toml", "w").write("\n".join(lines))
print(len(excl), "excluded")
