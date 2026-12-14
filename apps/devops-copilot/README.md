# 对话式 DevOps 运维平台（DevOps Copilot）

用自然语言管理 Jenkins 流水线：**DeepSeek 解析意图 → Jenkins REST API 执行 → 大模型输出中文报告**，
界面用 Streamlit。本项目是课堂单文件 `mcp_devops_chat.py` 的工程化重构版本，行为保持一致。

```
用户："帮我列出所有 jenkins 任务"
  └─ DeepSeek 解析意图  →  {"action": "list_jobs"}
     └─ JenkinsService.list_jobs()  →  GET /api/json
        └─ DeepSeek 整理结果  →  中文 Markdown 报告
```

## 目录结构

```
devops-copilot/
├── app.py                        # Streamlit 入口（约 100 行）
├── run.ps1                       # Windows 启动脚本
├── pyproject.toml                # 项目元数据 + pytest 配置
├── requirements.txt              # 运行时依赖
├── requirements-dev.txt          # 测试依赖
├── .env.example                  # 配置样例（复制成 .env）
├── devops_copilot/
│   ├── constants.py              # 默认值、动作枚举、中文文案
│   ├── config.py                 # AppConfig：环境变量 / .env
│   ├── exceptions.py             # 异常层次
│   ├── logging_setup.py          # 幂等日志配置
│   ├── models.py                 # IntentResult / JenkinsCredentials / LLMConfig
│   ├── utils.py                  # JSON 抽取、日志截断、时长格式化（纯函数）
│   ├── llm/
│   │   ├── client.py             # DeepSeekClient
│   │   └── prompts.py            # 系统提示词
│   ├── jenkins/
│   │   └── service.py            # JenkinsService
│   ├── orchestrator.py           # DevOpsOrchestrator（意图 → 动作 → 回复）
│   └── ui/
│       ├── state.py              # session_state 初始化
│       ├── sidebar.py            # 配置面板 + 连接测试
│       ├── chat.py               # 对话渲染与消息处理
│       └── debug.py              # 调试面板
└── tests/                        # 51 个单元测试，全部使用假对象，不碰真实环境
```

## 快速开始

```powershell
# 仓库根目录执行
cd apps/devops-copilot
pip install -r requirements.txt          # 已装过可跳过
copy .env.example .env                   # 填 Jenkins 地址和 DeepSeek 密钥
streamlit run app.py --server.headless=true
```

或者直接执行 `.\run.ps1`（自动使用 `deepseek` 环境的解释器）。

启动后浏览器打开 <http://localhost:8501>。

> `--server.headless=true` 可以跳过 Streamlit 首次运行的邮箱引导；不加的话终端会停在
> `Email:` 提示上，**此时服务还没绑定端口，浏览器打不开**，直接回车即可。

## 配置

优先级：**侧边栏输入 > 环境变量 > .env > 代码默认值**。

| 环境变量 | 说明 | 默认值 |
|---|---|---|
| `JENKINS_URL` | Jenkins 地址 | `http://jenkins.example.com:30008` |
| `JENKINS_USERNAME` | Jenkins 用户名 | 空 |
| `JENKINS_TOKEN` | API Token（也可填登录密码） | 空 |
| `DEEPSEEK_API_KEY` | DeepSeek 密钥（`sk-` 开头） | 空 |
| `DEEPSEEK_BASE_URL` | API 地址 | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | 模型名 | `deepseek-v4-pro` |
| `LLM_REASONING_EFFORT` | 思考强度 `low/high/max` | `high` |
| `LOG_LEVEL` | 日志级别 | `INFO` |

把密钥写进 `.env` 后就不必每次在侧边栏粘贴了（`.env` 已在 `.gitignore` 中）。

## 支持的动作

| action | 中文 | 需要 job_name |
|---|---|---|
| `list_jobs` | 列出所有任务 | 否 |
| `trigger_build` | 触发构建 | 是 |
| `get_build_status` | 查询构建状态 | 是 |
| `get_build_history` | 查询构建历史 | 是 |
| `get_build_log` | 获取构建日志 | 是 |
| `stop_build` | 停止构建 | 是 |
| `get_alerts` | 异常告警汇总 | 否 |
| `analyze_failure` | 失败日志排障分析 | 是 |
| `chat` | 普通对话（不碰 Jenkins） | 否 |

## 测试

```powershell
python -m pytest            # 51 passed
```

覆盖：JSON 抽取的三种格式、日志截断、时长格式化、意图模型容错、大模型调用参数、
Jenkins 连接/认证协商、构建状态解析、告警扫描、编排分发与错误分支。
测试全部使用 `tests/fakes.py` 里的假 Jenkins / 假 OpenAI，不依赖网络。

## 与课堂单文件的对应关系

| 原 `mcp_devops_chat.py` | 新位置 |
|---|---|
| `DEEPSEEK_*` / `SUPPORTED_ACTIONS` / `ACTION_LABELS` | `constants.py` |
| `IntentResult` / `JenkinsConfig` / `LLMConfig` | `models.py` |
| `_to_int` / `_extract_json` / `_truncate_log` / `_format_duration` | `utils.py` |
| `INTENT_SYSTEM_PROMPT` / `RESPONSE_SYSTEM_PROMPT` | `llm/prompts.py` |
| `DeepSeekClient` | `llm/client.py` |
| `JenkinsService` | `jenkins/service.py` |
| `DevOpsOrchestrator` | `orchestrator.py` |
| `init_session_state` / `render_sidebar` / `test_jenkins_connection` | `ui/sidebar.py` + `ui/state.py` |
| `render_chat_history` / `handle_user_message` | `ui/chat.py` |
| `format_intent_for_display` / `render_debug_panel` | `ui/debug.py` |
| `main()` | `app.py` |

## 相对原版的工程化改进

1. **分层**：常量 / 配置 / 模型 / 工具 / 大模型 / Jenkins / 编排 / 界面各自独立，`app.py` 只负责拼装。
2. **异常层次**：`JenkinsConnectionError`、`JenkinsAuthError`、`JobNotFoundError`、
   `BuildNotFoundError`、`LLMError`、`IntentParseError`，界面按类型给出不同中文提示，不再靠
   `str(exc)` 里找 "401/403" 猜。
3. **配置外置**：`.env` + 环境变量，密钥不再只能手工粘贴；也便于 CI 与容器化。
4. **依赖注入**：`JenkinsService(credentials, server_factory=...)`、`DeepSeekClient(config, client=...)`
   让单元测试可以完全离线。
5. **日志**：统一 `logging` 格式，幂等初始化（Streamlit 每次 rerun 都会重跑脚本）。
6. **测试**：51 个用例，`pytest` 一条命令跑完，重构时不会破坏原有行为。
7. **兼容修复**：`python-jenkins 1.8.x` 的 `get_version()` 首个请求不带认证，对
   "匿名访问返回 403" 的 Jenkins 会被误判为认证失败；`connect()` 里先用 `whoAmI` 完成认证协商。

## 常见问题

**1. 浏览器打不开 / 终端停在 `Email:`**
Streamlit 首启引导，回车即可；或用 `--server.headless=true`。

**2. 提示「Jenkins 认证失败：请检查用户名和 API Token」**
先确认地址端口可达（`Test-NetConnection <host> -Port 30008`），再确认用户名 + Token 同时填写。
API 接口用 Token，不是网页登录密码；但实验室环境用登录密码通常也能通过 Basic Auth。

**3. 提示「任务「xxx」不存在」**
用「列出所有任务」确认真实 job 名。本项目示例文案默认用 `jenkins-demo`。

**4. 大模型报 401**
密钥无效或复制时带了空格；`sk-` 开头且无空格。
