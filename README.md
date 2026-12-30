# skills合集

我本地自用、持续验证的好用 Skill 合集。后续我自己写的好用 Skill 都会上传到这里，方便在不同电脑、不同 Agent 宿主之间同步复用。

## 收录约定

- 每个 Skill 一个目录，必需包含 `SKILL.md`（名称、触发条件、输入输出与执行步骤）；
- 确定性处理型 Skill 优先配套 `scripts/`（校验器/工具）、`evals/`（回归测试）与 `feedback/FEEDBACK_LOG.md`（纠错回流），按自进化 Skill v2 的闭环标准维护；
- 上传前先脱敏：不提交密钥、Token、本机绝对路径、公司内部敏感配置与数据样例；
- 每个 Skill 在下方索引表登记一句话用途与触发词，过期或停用的及时下架并注明原因。

## 索引

| Skill | 用途 | 状态 |
|---|---|---|
| self-evolving-skill | 给其他 Skill 做自进化改造：定类、诊断、补校验与评测、建纠错回流 | 计划收录 |
| pgsql-schema | PGSQL 表结构变更与建表 DDL 生成（v2 含 validate_ddl.py 校验器） | 计划收录 |

后续新增 Skill 时同步更新本表。

## 使用方式

将某个 Skill 目录复制（或软链）到你常用 Agent 的 skills 目录即可，例如 `~/.agents/skills/`、`~/.claude/skills/`、`~/.codex/skills/` 或 `~/.gemini/config/skills/`，具体以各自宿主的加载路径为准。
