# -*- coding: utf-8 -*-
"""
self-evolving-skill 自动化回归与边界测试 (v2.0)
覆盖：
1. 自身诊断满分（验证 tooling_score 100 分修复、0 缺口、0 孤儿参考文档）
2. 默认 skills 根目录动态解析（无硬编码本机路径）
3. 思维/转发型 Skill 自动分类与按类豁免（不再被误判为急需改造）
4. 防刷分：空 scripts/、空 evals/、空 FEEDBACK_LOG.md 均不得虚高分
5. 处理型 Skill 缺脚本时准确报缺口，补齐后可达 100 分
6. 膨胀预警（>350 行）与孤儿参考文档检测
7. 非法/不存在目录优雅报错
"""

import sys
import tempfile
import unittest
from pathlib import Path

scripts_dir = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(scripts_dir))

from diagnose_skill import (
    BLOAT_LINE_LIMIT,
    default_skills_root,
    diagnose_skill,
)


class TestSelfEvolvingSkillV2(unittest.TestCase):
    def setUp(self):
        self.skill_root = Path(__file__).resolve().parent.parent

    def test_self_diagnosis_reaches_full_score(self):
        res = diagnose_skill(self.skill_root)
        self.assertEqual(res["skill_type"], "processing")
        self.assertEqual(res["dimensions"]["work_map"], 100)
        self.assertEqual(res["dimensions"]["tooling"], 100)
        self.assertEqual(res["dimensions"]["verification"], 100)
        self.assertEqual(res["dimensions"]["feedback"], 100)
        self.assertEqual(res["total_score"], 100)
        self.assertEqual(res["gaps"], [])
        self.assertEqual(res["orphan_references"], [])
        self.assertEqual(res["warnings"], [])

    def test_default_skills_root_is_dynamic_and_not_hardcoded(self):
        root = default_skills_root()
        self.assertEqual(root, self.skill_root.parent)
        src = (scripts_dir / "diagnose_skill.py").read_text(encoding="utf-8")
        self.assertNotIn(r"C:\Users", src)

    def test_thinking_skill_exempt_from_scripts_and_mermaid(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "grill-alias"
            d.mkdir()
            (d / "SKILL.md").write_text(
                "---\nname: grill-alias\ndescription: interview helper\n---\nInvoke the `grilling` skill.\n",
                encoding="utf-8",
            )
            res = diagnose_skill(d)
            self.assertEqual(res["skill_type"], "thinking")
            self.assertIsNone(res["dimensions"]["work_map"])
            self.assertIsNone(res["dimensions"]["tooling"])
            self.assertIsNone(res["dimensions"]["verification"])
            self.assertEqual(res["gaps"], [])

    def test_empty_dirs_and_stub_files_cannot_game_scores(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "fake-skill"
            (d / "scripts").mkdir(parents=True)
            (d / "evals").mkdir()
            (d / "feedback").mkdir()
            (d / "SKILL.md").write_text(
                "# Fake DDL SQL Generator\nGenerate PGSQL DDL and convert JSON/XML/CSV.\n",
                encoding="utf-8",
            )
            (d / "scripts" / "empty.py").write_text("   \n", encoding="utf-8")
            (d / "evals" / "empty_eval.py").write_text("", encoding="utf-8")
            (d / "feedback" / "FEEDBACK_LOG.md").write_text("# Template only\n", encoding="utf-8")

            res = diagnose_skill(d, skill_type="processing")
            self.assertEqual(res["scripts_count"], 0)
            self.assertFalse(res["has_evals"])
            self.assertEqual(res["dimensions"]["tooling"], 0)
            self.assertEqual(res["dimensions"]["verification"], 0)
            self.assertEqual(res["feedback_state"], "stub")
            self.assertEqual(res["dimensions"]["feedback"], 20)

    def test_workflow_skill_does_not_require_scripts(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "delivery-flow"
            d.mkdir()
            (d / "SKILL.md").write_text(
                "# Flow\n## 阶段 1\n第一步 调研\n## 阶段 2\n门禁 确认\n验收标准：通过回归测试。\n",
                encoding="utf-8",
            )
            res = diagnose_skill(d)
            self.assertEqual(res["skill_type"], "workflow")
            self.assertIsNone(res["dimensions"]["tooling"])
            self.assertEqual(res["dimensions"]["work_map"], 100)

    def test_orphan_reference_and_bloat_warnings(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "bloated-skill"
            (d / "references").mkdir(parents=True)
            body = "\n".join([f"line {i}" for i in range(BLOAT_LINE_LIMIT + 10)])
            (d / "SKILL.md").write_text(f"# Bloated\n{body}\n", encoding="utf-8")
            (d / "references" / "unused-guide.md").write_text("duplicate text", encoding="utf-8")

            res = diagnose_skill(d)
            self.assertEqual(res["orphan_references"], ["references/unused-guide.md"])
            self.assertEqual(len(res["warnings"]), 2)

    def test_missing_directory_returns_error(self):
        res = diagnose_skill(Path("/nonexistent/skill/path/xyz"))
        self.assertIn("error", res)

    def test_manual_type_override(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "override-skill"
            d.mkdir()
            (d / "SKILL.md").write_text("# Simple note\nJust a short note.\n", encoding="utf-8")
            res = diagnose_skill(d, skill_type="processing")
            self.assertEqual(res["skill_type"], "processing")
            self.assertIsNotNone(res["dimensions"]["tooling"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
