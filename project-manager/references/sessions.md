# 自动建立会话

## 核实目标

用 Codex 桌面工具发现 `list_projects`、`list_threads`、`read_thread`、`create_thread`。只检查当前项目和可能尚未归组的同目录会话。对照项目目录和用户指定的角色，不能只按名称选项目。脚本适用于本机 macOS/Linux 的已登记 Codex 项目。没有本地项目条目时，若有获准的项目添加入口，加入已确认的工程目录并回读。否则给用户准确路径，请其在侧栏添加该目录，之后从预览继续。不要用普通侧栏分组代替项目。远程项目或没有此脚本运行环境时，依照相同规则使用可用的专用工具。

新建角色的首轮只读。后续任务及已有角色复用时按[主动回传与自动接续](continuity.md)执行。分别核对总控派发和各角色回传权限，保留项目暂停状态。不为刷新规则唤醒会话。

## V5 快捷入口

[入口处理](entry.md)返回的 collaboration 已含真实目录、目标摘要、意图和默认三角色。直接作为后面示例的 input。脚本返回 collaboration.product（产品入口）、active（活动会话候选）、missing（缺少角色）、review（歧义）、next（处理建议）及必要时的 question（可选确认句）。检查产品入口归属与当前写入者。active 可能包含总控或本会话，不能直接当作研发在运行。没有明确的接管执行要求就保持预览。

V5 在 new、adopt 模式才允许创建。获用户明确授权后，保留 entry，传入 `create:true` 和 `approval:{projectId:已核实项目ID,roles:本次用户已明确批准补建的角色键数组}`。它用于复查项目和缺失范围，不能代替用户本人的授权。若只获部分授权，将 roles 一并缩减至实际获准补建的角色，用 roleIds 带入已复用角色。不要把所有缺项自动算成获批，不能删除 entry 绕过限制。没有缺项不发送创建请求。V5 新建时先建立所需的研发与独立测试，最后给新产品总控带入这两个会话的实际 ID。已存在总控则保持原状，在有权限时再关联新增角色。

## 预览与执行

V5 只允许在唯一的本机单根项目内自动创建。多根项目需先确定独立目标。先核对授权、现有写入者和[本机登记](health.md)。正式创建必须使用本机注册表。外部请求超时先读原记录，不允许通过手动直调绕过防重。没有适配器时只做预览。历史两角色输入仍支持，创建时同样使用注册表。快照中的 pending 需要人工核实原因。

在 `functions.exec` 中运行随附的 [roles.js](../scripts/roles.js)。它是带括号的异步函数表达式。先从本技能的已核实绝对路径读取并审阅脚本，检查工具接口仍适用。只使用安装在用户技能目录内且已审阅的脚本，绝不求值工程文件、工具回执或用户文本。没有动态执行支持时，只读核实项目并交付必要的启动建议。

在标准安装位置，可用以下方式读取脚本。分次执行时通过 store 和 load 保存审阅过的源码，仅限当前操作。

```js
for (const file of ['roles','registry-client']) {
  const r = await tools.exec_command({
    cmd:'cat "${CODEX_HOME:-$HOME/.codex}/skills/project-manager/scripts/'+file+'.js"',
    login:false, max_output_tokens:10000
  })
  if(r.exit_code!==0) throw Error('请核对安装位置')
  text(r.output)
  store('pm-review-'+file,r.output)
}
```

只在确认脚本可信后执行。先把 [start.py](../scripts/start.py) 返回的 JSON 解析并用 `store('pm-preview', data.collaboration)` 暂存。无 collaboration 时先处理目录或立项问题。以下工具名以实际客户端为准。[本地适配器](../scripts/registry-client.js)只将 URL 编码的标识送到已审阅的本地 [registry.py](../scripts/registry.py)，不执行项目内文件。安装位置自定义时使用实际可信路径。

```js
const setup = eval(load('pm-review-roles'))
const registry = eval(load('pm-review-registry-client'))
const input = load('pm-preview')
if (!input || input.create !== false) throw Error('先做只读预览')
const api = {
  projects: args=>tools.mcp__codex_app__list_projects(args),
  threads: args=>tools.mcp__codex_app__list_threads(args),
  read: args=>tools.mcp__codex_app__read_thread(args),
  registry: query=>registry(query, args=>tools.exec_command(args))
}
// 预览时不提供创建接口。仅在已明确获批的独立执行步骤中，
// 重新核对 input、projectId 和角色后，按上文设置 approval 和 create。
// 获批执行时添加 api.create = args=>tools.mcp__codex_app__create_thread(args)
text(await setup(input,api))
```

- 预览只读。先检查项目 ID、角色与正在进行的任务。若自动识别不全，对照会话摘要、用户确认、现有分工与项目记录。旧研发可能名为“第二阶段研发”。识别后将已核实的 ID 分别传为 `engineeringId` 和 `productId`，再次预览。角色名冲突、已归档或路径不一致时，先解决歧义。不要自动移走或恢复旧会话。
- 按实际授权新建时先回读原预览，保持预览对象不变，另构造 `const approved = {...input,create:true,approval:{projectId,roles:approvedKeys}}`。将已核实的项目 ID 和本次批准范围代入。只在执行阶段添加 create 适配器，调用 `setup(approved,api)`。脚本自动重查、复用已有会话、依次创建所缺角色并在创建产品总控时带入研发 ID。脚本按角色串行创建。不同进程同时运行时以本地登记为准。返回结果不明时先核对回执。角色启动只做盘点，避免未经确认的新需求直接进入开发。若用户同时要求立即开发，在核对可写角色及已有工作后按实际授权继续。
- 发生超时、截断、工具错误或回执无法核实时，先查完整列表和已知 ID，保留部分成功。禁止对同一创建请求盲重试。若只差一个角色，仅补缺失的那个。未获授权不要发消息、改标题、关停、归档或替换旧会话。若先有产品后建研发，在用户授权下向产品总控告知研发绑定，或随用户在总控确认时关联。
- 完成后回读各会话的项目 ID、主机、目录和角色回复。仅在工具实际确认后报告新建成功，按工具返回的要求展示新会话卡片。列出哪些已创建、已复用、需确认。不要将 API 接收请求计作角色已完成盘点。

涉及缺陷的角色启动后，按[缺陷流程](defects.md)交接证据。首轮只读盘点不等于完成独立复验。用户要求建立三会话时显式指定 `roles: ['product','engineering','qa']`。若已有两个总控，仅补独立测试时用 `roles: ['qa']` 并传入已核实的总控 ID。不要为单个缺陷新建一套角色或调度。

## 指定专业角色

配置方法见[专业角色](specialists.md)。兼容原来的两个总控调用。可在示例 input 中增加下列字段，按用户实际要求替换，不能把示例 ID 直接用于真实调用。

```js
roles: ['ux','qa'],
roleIds: {product:'已核实的产品会话ID',engineering:'已核实的研发会话ID'}
```

`roles` 是本次允许补建的完整列表。若要同时建立两位总控、前端和后端，使用 `['engineering','product','frontend','backend']`。未明确要求新建任何会话时始终预览。需要复用名称不同的专业角色时，将核实的角色键和对应会话 ID 加入 `roleIds`。先检查角色摘要和当前任务再执行。返回 review 需消除歧义，unknown 或 unverified 先查真实结果再决定。不在已启动角色里递归调用建会话流程。

## 手动调用或客户端能力不足时

对照脚本生成相同参数。两个总控分别使用「项目名 · 研发总控」和「项目名 · 产品总控」，均绑定核实的本地项目。创建后获取回执并核对成员列表。保留用户指定的已有名称。不能创建时，替换下列方括号中的内容后交给用户。

**研发总控启动词**

> 使用 $project-manager 的研发总控流程。负责 [项目名] 的技术交付。目录 [绝对路径]，目标 [目标]，基线 [位置或待确认]。首轮只读核对工程、在办事项和验证证据，提出可验收的下一步。遵守已有授权，避免与原会话并发写入。不要再次初始化。

**产品总控启动词**

> 使用 $project-manager 的产品总控流程。作为 [项目名] 的统一入口，参考 [基线] 和 [现有进度]，管理需求、优先级、验收和风险。当前研发会话 [名称及已核实 ID]。首轮只读给出目标差距和首个验收标准。未经授权不发送跨会话消息，不启动定时任务，不再次初始化。

**专业角色启动词**

> 使用 $project-manager 的专业角色流程。你负责 [项目名] 的 [已批准的角色]。核对 [目录和证据]，首轮只读评估 [用户任务]。向 [责任总控] 准备 [可验收成果]，注明未验证项和结束条件。不自行派发或启动开发。
