# Bond Todo

轻量化 Windows 桌面待办事项应用（Python + PySide6 + JSON 本地存储）。

## 标准文件指引

| 文件 | 用途 |
|---|---|
| `docs/01-requirements.md` | 开发需求（唯一权威来源） |
| `docs/02-tech-spec.md` | 技术规范（栈、结构、数据模型、存储、编码约定） |
| `docs/03-design-spec.md` | 设计规范（淡蓝主题、布局、状态样式） |
| `docs/04-roadmap.md` | 执行步骤 / 开发计划（分阶段） |
| `docs/05-dev-log-standard.md` | 开发日志规范 |
| `docs/06-test-checklist.md` | 验收测试清单 |
| `devlogs/` | 每日开发日志（`YYYY-MM-DD.md`，模板 `_TEMPLATE.md`） |

## 工作说明

1. **分阶段推进**：严格按 `docs/04-roadmap.md` 的阶段执行，每阶段结束向用户汇报并确认后再进入下一阶段，不一口气做太多。
2. **开发日志**：每次会话开始时检查 / 创建当天 `devlogs/YYYY-MM-DD.md`；会话结束前更新其中的「完成事项」与「待办事项」。规范见 `docs/05-dev-log-standard.md`。
3. **需求变更**：先更新 `docs/01-requirements.md` 并与用户确认，再改代码。
4. **技术约束**：遵循 `docs/02-tech-spec.md`（分层、JSON 存储、路径统一由 `storage` 模块提供，禁止散落硬编码）。
5. **UI 规范**：遵循 `docs/03-design-spec.md`（淡蓝主题、简洁直观）。
6. **编码**：注释用中文，关键逻辑必注释；不实现用户未要求的大功能。
7. **沟通**：用中文与用户沟通；覆盖 / 删除 / 外部发布等不可逆操作先确认。

## 常用命令

代码修改完成并验证通过后，直接重新打包 Windows 版。打包无需额外确认。

- 安装依赖：`python -m pip install -r requirements.txt`
- 安装开发 / 构建依赖：`python -m pip install -r requirements-dev.txt`
- 运行：`python src/main.py`
- 生成图标：`python build/gen_icon.py`
- 打包：`python -m PyInstaller build/build.spec --noconfirm`（产物在 `dist/BondTodo.exe`）
