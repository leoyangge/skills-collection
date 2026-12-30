# -*- coding: utf-8 -*-
"""
Skill 自进化能力诊断脚本 (v2.0)
支持先给目标 Skill 定类（processing / workflow / thinking），再按适用维度诊断：
1. 结构化 / 工作地图 (Work Map)
2. 工具化 / 脚本能力 (Tooling / CLI) —— 仅处理型必选
3. 可验证 / 评估机制 (Verification / Evals) —— 思维型豁免
4. 可改进 / 反馈沉淀 (Feedback Loop)
同时检查 SKILL.md 膨胀与 references/ 孤儿文件，并防止空目录/空文件刷分。
"""

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

SCRIPT_EXTENSIONS = {".py", ".sh", ".ps1", ".js", ".mjs", ".ts", ".bat", ".cmd"}
BLOAT_LINE_LIMIT = 350

PROCESSING_SIGNALS = re.compile(
    r"(ddl|sql|pgsql|docx|pptx|xlsx|pdf|csv|json|xml|html|markdown|markitdown|convert|extract|validate_|scripts/|python\s|cli|渲染|建表|改表|转换|提取|生成.*文档|脚本)",
    re.IGNORECASE,
)
WORKFLOW_SIGNALS = re.compile(
    r"(flowchart|sequenceDiagram|工作地图|流水线|闭环|门禁|派单|验收|盲审|阶段\s*[1-9]|step\s*[0-9]|第一步|第二步|handoff|worktree|review|orchestrat|ticket|spec|tdd)",
    re.IGNORECASE,
)
THINKING_SIGNALS = re.compile(
    r"(grill|访谈|追问|ponytail|yagni|simplest|lazy|思维|转发|alias|转调|invoke\s+the\s+`?\w+`?\s+skill)",
    re.IGNORECASE,
)


def default_skills_root() -> Path:
    """按脚本自身位置动态定位 skills 根目录，避免硬编码本机绝对路径。"""
    return Path(__file__).resolve().parents[2]


def list_real_scripts(scripts_dir: Path) -> List[Path]:
    """仅统计有效非空脚本文件（过滤 __pycache__、.pyc 与空壳占位文件）。"""
    if not scripts_dir.is_dir():
        return []
    files = []
    for p in scripts_dir.iterdir():
        if p.is_file() and p.suffix.lower() in SCRIPT_EXTENSIONS:
            try:
                if p.stat().st_size > 20 and p.read_text(encoding="utf-8", errors="ignore").strip():
                    files.append(p)
            except OSError:
                continue
    return files


def has_real_evals(evals_dir: Path, script_files: List[Path]) -> bool:
    """检查是否存在非空自动化评测/校验脚本（防止空目录或空文件刷分）。"""
    if evals_dir.is_dir():
        for p in evals_dir.iterdir():
            if p.is_file() and p.suffix.lower() in SCRIPT_EXTENSIONS:
                try:
                    if p.stat().st_size > 20 and p.read_text(encoding="utf-8", errors="ignore").strip():
                        return True
                except OSError:
                    continue
    return any(
        any(k in f.name.lower() for k in ("test", "eval", "validate", "check"))
        for f in script_files
    )


def inspect_feedback_log(feedback_file: Path) -> str:
    """区分 'dated'（含真实日期演进记录）、'stub'（仅有模板或空文件）、'none'。"""
    if not feedback_file.is_file():
        return "none"
    try:
        txt = feedback_file.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return "none"
    if not txt:
        return "none"
    if re.search(r"\b20\d{2}-\d{2}-\d{2}\b", txt):
        return "dated"
    return "stub"


def find_orphan_references(skill_dir: Path, skill_content: str) -> List[str]:
    """找出 references/ 下未在 SKILL.md 中引用的孤儿 Markdown 文档。"""
    ref_dir = skill_dir / "references"
    if not ref_dir.is_dir():
        return []
    orphans = []
    for p in sorted(ref_dir.glob("*.md")):
        if p.name not in skill_content:
            orphans.append(f"references/{p.name}")
    return orphans


def classify_skill(skill_dir: Path, content: str, script_files: List[Path]) -> str:
    """将 Skill 自动分类为 processing（处理型）/ workflow（流程型）/ thinking（思维/转发型）。"""
    lines = [ln for ln in content.splitlines() if ln.strip()]
    proc_hits = len(PROCESSING_SIGNALS.findall(content))
    wf_hits = len(WORKFLOW_SIGNALS.findall(content))
    think_hits = len(THINKING_SIGNALS.findall(content))

    # 极短转发/展示型 Skill（且无明显多阶段工作流或本地脚本）归为 thinking
    if len(lines) <= 25 and not script_files and wf_hits < 3:
        return "thinking"
    if not script_files and think_hits >= 3 and think_hits >= proc_hits:
        return "thinking"
    if script_files or (proc_hits >= 4 and proc_hits >= wf_hits):
        return "processing"
    if wf_hits >= 3 and wf_hits >= think_hits:
        return "workflow"
    if think_hits >= 2 or (proc_hits == 0 and wf_hits < 2):
        return "thinking"
    return "workflow"


def diagnose_skill(skill_dir: Path, skill_type: str = "auto") -> Dict:
    if not skill_dir.is_dir():
        return {"error": f"Directory not found: {skill_dir}"}

    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        return {"error": f"SKILL.md not found in: {skill_dir}"}

    content = skill_file.read_text(encoding="utf-8", errors="ignore")
    line_count = len(content.splitlines())
    scripts_dir = skill_dir / "scripts"
    script_files = list_real_scripts(scripts_dir)

    resolved_type = classify_skill(skill_dir, content, script_files) if skill_type == "auto" else skill_type

    # 1. 工作地图 (Work Map)
    has_mermaid = bool(re.search(r"```mermaid", content, re.IGNORECASE))
    has_structured_steps = bool(
        re.search(r"(工作地图|工作流|执行步骤|执行地图|Workflow|阶段\s*[0-9]|第[一二三四五零0-9]+步|##\s*[0-9]+)", content, re.IGNORECASE)
    )
    has_gate_or_io = bool(re.search(r"(门禁|Gate|输入|输出|边界|红线|约束|Checklist|自检)", content, re.IGNORECASE))
    work_map_score: Optional[int]
    if resolved_type == "thinking":
        work_map_score = None
    else:
        work_map_score = 0
        if has_structured_steps:
            work_map_score += 50
        if has_mermaid or has_gate_or_io:
            work_map_score += 50

    # 2. 工具能力 (Tooling) — 修复 70 分上限 Bug，且仅 processing 必选
    has_runnable_cmd = bool(
        re.search(r"(python\s+[^\n]+|bash\s+|scripts/[\w\-]+\.|\bcli\b|`[a-z0-9\-_]+\s+--?[a-z])", content, re.IGNORECASE)
    )
    tooling_score: Optional[int]
    if resolved_type != "processing":
        tooling_score = None
    else:
        tooling_score = 0
        if script_files:
            tooling_score += 70
            if has_runnable_cmd:
                tooling_score += 30
        elif has_runnable_cmd:
            tooling_score += 60

    # 3. 验证机制 (Verification) — thinking 豁免，防空目录刷分
    eval_present = has_real_evals(skill_dir / "evals", script_files)
    has_verify_criteria = bool(
        re.search(r"(验证机制|自动验证|验收标准|自检清单|回归测试|assert|eval|verify|测试)", content, re.IGNORECASE)
    )
    verification_score: Optional[int]
    if resolved_type == "thinking":
        verification_score = None
    else:
        verification_score = 0
        if eval_present:
            verification_score += 60
        if has_verify_criteria:
            verification_score += 40

    # 4. 反馈机制 (Feedback) — 区分有真实日期记录 vs 空壳
    fb_state = inspect_feedback_log(skill_dir / "feedback" / "FEEDBACK_LOG.md")
    has_anti_patterns = (
        any(p.stat().st_size > 20 for p in (skill_dir / "references").glob("*anti*"))
        if (skill_dir / "references").is_dir()
        else False
    )
    has_feedback_mention = bool(
        re.search(r"(FEEDBACK_LOG|反馈记录|纠错|反模式|避坑|错例|经验复盘|演进)", content, re.IGNORECASE)
    )
    feedback_score: Optional[int]
    if resolved_type == "thinking" and fb_state == "none" and not has_feedback_mention:
        feedback_score = None
    else:
        feedback_score = 0
        if fb_state == "dated":
            feedback_score += 60
        elif has_anti_patterns:
            feedback_score += 40
        elif fb_state == "stub":
            feedback_score += 20
        if has_feedback_mention:
            feedback_score += 40

    dimensions = {
        "work_map": work_map_score,
        "tooling": tooling_score,
        "verification": verification_score,
        "feedback": feedback_score,
    }
    active_scores = [v for v in dimensions.values() if v is not None]
    total_score = round(sum(active_scores) / len(active_scores)) if active_scores else 100

    # 识别待提升项与卫生警告
    gaps: List[str] = []
    if work_map_score is not None and work_map_score < 60:
        gaps.append("缺乏清晰工作步骤或显式门禁/边界说明")
    if tooling_score is not None and tooling_score < 60:
        gaps.append("处理型 Skill 缺乏封装的确定性脚本或明确可运行命令")
    if verification_score is not None and verification_score < 60:
        gaps.append("缺乏自动化校验/评测脚本或明确验收清单")
    if feedback_score is not None and feedback_score < 60:
        gaps.append("缺乏含真实记录的 FEEDBACK_LOG.md 或纠错回流说明")

    warnings: List[str] = []
    if line_count > BLOAT_LINE_LIMIT:
        warnings.append(f"SKILL.md 共 {line_count} 行（超过 {BLOAT_LINE_LIMIT} 行膨胀预警线），建议将模板/样例下沉至 references/")
    orphans = find_orphan_references(skill_dir, content)
    if orphans:
        warnings.append(f"存在未在 SKILL.md 引用的孤儿参考文档: {', '.join(orphans)}")

    return {
        "name": skill_dir.name,
        "path": str(skill_dir),
        "skill_type": resolved_type,
        "line_count": line_count,
        "total_score": total_score,
        "dimensions": dimensions,
        "scripts_count": len(script_files),
        "has_evals": eval_present,
        "feedback_state": fb_state,
        "orphan_references": orphans,
        "gaps": gaps,
        "warnings": warnings,
    }


def _fmt_score(val: Optional[int]) -> str:
    return "豁免" if val is None else f"{val:>3}"


def print_report(res: Dict) -> None:
    if "error" in res:
        print(f"[ERROR] {res['error']}")
        return
    d = res["dimensions"]
    print("\n==================================================")
    print(f"Skill 诊断报告: {res['name']}  [类型: {res['skill_type']}]")
    print(f"路径: {res['path']}  (SKILL.md: {res['line_count']} 行)")
    print(f"按类适配健康度: {res['total_score']} / 100")
    print("--------------------------------------------------")
    print(f"1. 工作地图 (Work Map)   : {_fmt_score(d['work_map'])}")
    print(f"2. 工具能力 (Tooling)     : {_fmt_score(d['tooling'])} (有效脚本: {res['scripts_count']} 个)")
    print(f"3. 验证机制 (Verification): {_fmt_score(d['verification'])} (有效评测: {res['has_evals']})")
    print(f"4. 反馈机制 (Feedback)    : {_fmt_score(d['feedback'])} (日志状态: {res['feedback_state']})")
    print("--------------------------------------------------")
    if res["gaps"]:
        print("【建议补强项 (Gaps)】:")
        for gap in res["gaps"]:
            print(f"  - {gap}")
    else:
        print("【评价】当前类型下的适用支柱均已达标！")
    if res["warnings"]:
        print("【卫生预警 (Warnings)】:")
        for w in res["warnings"]:
            print(f"  - {w}")
    print("注：启发式评分仅用于排改造优先级，最终以人工与真实任务验收为准。")
    print("==================================================\n")


def scan_all_skills(skills_dir: Path) -> None:
    results = []
    for d in sorted(skills_dir.iterdir()):
        if d.is_dir() and (d / "SKILL.md").is_file():
            results.append(diagnose_skill(d))

    results.sort(key=lambda x: (x["total_score"], x["name"]))
    print(f"\n{'Skill 名称':<26} | {'类型':<10} | {'总分':<4} | {'地图':<4} | {'工具':<4} | {'验证':<4} | {'反馈':<4} | {'优先级'}")
    print("-" * 92)
    for r in results:
        d = r["dimensions"]
        if r["skill_type"] == "thinking" and not r["gaps"] and not r["warnings"]:
            prio = "豁免/轻量"
        elif r["total_score"] < 40:
            prio = "高 (优先补强)"
        elif r["total_score"] < 75:
            prio = "中 (按需补强)"
        else:
            prio = "低 (已较完善)"
        print(
            f"{r['name']:<26} | {r['skill_type']:<10} | {r['total_score']:<4} | "
            f"{_fmt_score(d['work_map']):<4} | {_fmt_score(d['tooling']):<4} | "
            f"{_fmt_score(d['verification']):<4} | {_fmt_score(d['feedback']):<4} | {prio}"
        )
    print("\n注：启发式评分仅用于排改造优先级；思维/转发型 Skill 默认豁免脚本与 Mermaid。")


def main() -> None:
    parser = argparse.ArgumentParser(description="Skill 自进化能力按类诊断工具 (v2.0)")
    parser.add_argument("--skill", type=str, help="单个 Skill 路径或名称")
    parser.add_argument(
        "--type",
        type=str,
        default="auto",
        choices=["auto", "processing", "workflow", "thinking"],
        help="指定 Skill 类型（默认 auto 自动判定）",
    )
    parser.add_argument("--all", action="store_true", help="扫描 skills 目录下所有 Skill")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出（仅单个 Skill）")
    args = parser.parse_args()

    skills_root = default_skills_root()

    if args.all:
        scan_all_skills(skills_root)
    elif args.skill:
        p = Path(args.skill)
        if not p.is_dir():
            p = skills_root / args.skill
        res = diagnose_skill(p, skill_type=args.type)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print_report(res)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
