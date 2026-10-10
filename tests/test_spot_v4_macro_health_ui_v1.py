import unittest
from pathlib import Path
import subprocess, re, tempfile, shutil
from scripts.patch_spot_v4_macro_health_ui_v1 import patch
ROOT=Path(__file__).resolve().parents[1]
class MacroHealthPatchTest(unittest.TestCase):
  def test_patched_functions(self):
    js=(ROOT/"spot_v4_web/static/app.js").read_text()
    self.assertIn('const hasIncompleteEvidence = degraded.length > 0 || macro.source_complete === false',js)
    self.assertIn('minsRaw == null || minsRaw === "" ? null',js)
    self.assertIn('macro.minutes_to_event == null || macro.minutes_to_event === ""',js)
    self.assertIn('const reactionPending = macroView.hasEventMismatch || !macro.reaction_snapshot_id',js)
    self.assertIn('rows.find(x => x?.source === "MACRO_EVENT_STATE")',js)
    self.assertNotIn('Number.isFinite(Number(macro.minutes_to_event))',js)
  def test_node_parser(self):
    subprocess.run(["node","--check",str(ROOT/"spot_v4_web/static/app.js")],check=True)
  def test_stage_idempotent_absent(self):
    with tempfile.TemporaryDirectory() as td:
      stage=Path(td); shutil.copytree(ROOT/"spot_v4_web",stage/"spot_v4_web")
      with self.assertRaises(AssertionError):
        patch(stage,ROOT) # Prevent double patching existing fixed release.
if __name__=="__main__": unittest.main()
