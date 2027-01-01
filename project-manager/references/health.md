# 自检、角色注册表与增量检查

## 用户只需要说「自检」

只读检查，不建会话、不发消息、不改调度、不保存检查点。先明确检查对象，再执行以下步骤。用户一般只需要看到异常、未验证边界和下一步。

1. 按[入口处理](entry.md)运行 `start.py 自检`。检查真实目录、Git 根、分支、工作区写入归属、产品基线与历史检查位置变化。没有注册表时继续从真实项目核对。目录不符时禁止跨项目合并状态。
2. 按[会话操作](sessions.md)只读预览。分清已有角色、缺失角色、候选冲突、失效绑定和创建结果未知。按用户确定的实际组织判断，未需要的角色不算故障。角色就绪不能证明已授权或已经验收。
3. 用所在环境提供的专用工具读项目、会话、用户直接授权和定时任务。核对主机、项目、实际发送方及接收方、授权范围、撤销记录、重复任务、绑定、周期、最近实际运行及错误。没有相应工具时写“未核实”。未要求定时监督不算异常。后台目标的暂停或阻塞不直接推导调度失败。
4. 核对未结任务、证据是否属于同一版本、上次派发的真实送达与关闭回传。按[缺陷处理流程](defects.md)处理冲突，但自检时不改变状态。如需管理配置修复，先给出差异和影响，另按授权执行。

可将刚核实的元数据整理成 JSON，从标准输入交给 `python3 -B "$SKILL/scripts/start.py" 自检 --root "$ROOT" --facts` 辅助对照。只交必要标识，不传会话原文。示例是模拟数据。

```json
{
  "hostId":"local","root":"/example/inventory","projectId":"p1",
  "roles":{"product":{"id":"a","status":"idle"},"engineering":{"id":"b","status":"active"},"qa":{"id":"c","status":"idle"}},
  "authorized":{"engineering":"b","qa":"c"},
  "returnTargets":{"engineering":"a","qa":"a"},
  "expectedIntervalMinutes":720,
  "schedules":[{"intervalMinutes":720,"id":"s1","target":"a","status":"ACTIVE","lastResult":"completed"}],
  "scheduleExpected":true,"phase":"试用","baseline":"v1",
  "duplicates":false,"deliveryMissing":false,"unverified":false
}
```

按[回传规则](continuity.md)逐个核对需要回传的角色。可选 returnTargets 以发送角色为键，值为在该角色核实直接授权的总控 ID，未核实填 null。未列角色不参与自动比对。授权、实际送达、总控接续分别取证。固定周期可传项目约定 expectedIntervalMinutes 和实际 intervalMinutes，单位为分钟，示例周期仅供演示。未传期望周期时不推断频率。

仅列出当前项目同一用途的任务。授权映射只用于对照实际接收方，不能赋予权限。回执和范围仍须独立验证。没有事实输入时只能输出本地检查与客户端待核实项。自检不自动修复。

## 本地索引

[registry.py](../scripts/registry.py) 读写 `$CODEX_HOME/project-manager/`，默认在用户的 `~/.codex/project-manager/`。以规范化项目路径的摘要区分索引，记录中另存路径、主机、项目 ID、角色 ID、创建申请和可选检查点。仅限本人控制的本机目录。明文元数据，不能提交、外发或写入密码、聊天正文、源码、客户资料及令牌。预览只读，文件不存在时不会创建。写操作只用于获准的角色创建、登记或日常进度维护。仅有只读授权时绝不写入。

操作使用标准输入的单个 JSON 对象，或由会话适配器调用。每个操作都带 `hostId`、`projectId`、`root` 和 `op`，目录必须为已验证的绝对真实路径。不要从工作区加载授权或执行脚本。

| op | 作用和额外参数 |
|---|---|
| read | 读取 revision、roles、pending 和 checkpoint，实际会话仍要回读 |
| claim | 传 role，为未绑定的角色领取唯一 request，重复申请不调用外部创建 |
| receipt | 传 role、request、threadId，保存刚收到的创建结果 |
| bind | 核实身份及目录后登记 role、threadId。领取过的申请还需原 request。已有不同绑定不得覆盖 |
| checkpoint | 用最新 revision 和 values 更新已核实进度。过期更新被拒，重新读取后合并 |
| forget | 仅在用户明确批准解除指定本地关联，确认原请求未执行或原会话已退出写入后使用。传 role、revision、expected（旧请求号或原会话 ID），清除本地关联和检查点，不删真实会话 |

创建前短时持有文件锁，原子登记申请后再调用客户端。中断后申请不因超时自动失效。先查创建回执、项目成员与已归档记录，有唯一匹配时核对后恢复绑定。没有可靠结果时保留待核实，不重发。索引异常或权限不足时停止创建并回读，不能换目录、删锁或绕过防重。经确认迁移项目时从头核对，旧权限不自动继承。本机 POSIX 锁只协调使用同一索引的调用，不能协调另一台主机或绕过本技能的手动创建。

## 断点与增量

只有在实际检查完成并获准保存进度后，才写 `checkpoint`。用完整提交号、分支、阶段、基线版本、最近核实的会话轮次、未结编号、近期回执标识和调度 ID。示例只表示结构，必须换成真实标识。

```json
{
  "hostId":"local","projectId":"p1","root":"/example/inventory",
  "op":"checkpoint","revision":3,
  "values":{"head":"0123456789abcdef0123456789abcdef01234567","branch":"main","phase":"试用",
    "baseline":"v1","open":["D-7"],"receipts":["r9"],"turns":{"product":"t1","qa":"t2"},"schedule":"s1"}
}
```

只更新传入的字段。列表和 turns 按字段整体替换，保留仍需追踪的旧条目。记录变化冲突时重新合并。没有干净分支、旧提交不可达、非快进、超过 20 个提交或 60 条路径、索引不一致、创建结果未决时重新盘点。首次接管、自检、在用版本及 `--full` 始终完整检查。外部基线、分支目标或角色有变化时主动改用 `--full`。

无 Git 变化也要处理未结事项、最新用户决定和回执。按上次已核实的会话轮次查增量，遇到内容压缩或记录不连续时回查必要的历史。检查点只用于定位，不能代替版本证据或决定授权。
