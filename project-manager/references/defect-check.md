# 只读检查单个缺陷的记录

按需使用 [defect.py](../scripts/defect.py)。它不写入、不派单、不执行测试、不更改目标或定时任务。输入可以从已核实的会话和项目记录临时整理，用标准输入即可。没有证据的字段留空或省略，不能编造回执。无需把 JSON 保存到项目。仅判断记录结构与流程一致性，不能证明文件真实、授权有效或测试已运行。仍要核对原始证据。

```sh
python3 -B "$SKILL/scripts/defect.py" - --require-complete
```

将下面的合成示例作为标准输入。也可把 `-` 替换为获准的本地 JSON 文件路径。正常输出为轮次、状态、下一步和 `complete`。记录冲突退出码为 2，使用 `--require-complete` 时未闭环返回 1，已闭环返回 0。示例中的短标识代表已核对的不同会话及证据位置，不可照搬作真实记录。

```json
{
  "project": "示例库存",
  "id": "INV-7",
  "scope": "本地模拟入库，桌面版",
  "expected": "刷新后保留同一笔入库，重试不会重复登记",
  "product": "pm",
  "engineering": "dev",
  "qa": "test",
  "requireQA": true,
  "cases": [
    "刷新回查",
    "重复提交"
  ],
  "rounds": [
    {
      "failedBuild": "B1",
      "failure": "录屏1，刷新后记录消失",
      "repro": "登记一件再刷新",
      "accepted": "研发确认记录1",
      "build": "B2",
      "selfTest": "研发记录2",
      "selfPassed": true,
      "verifier": "test",
      "dispatch": {
        "to": "test",
        "build": "B2",
        "receipt": "发送1",
        "ack": {
          "id": "测试接收1",
          "by": "test",
          "action": "dispatch",
          "round": 1,
          "project": "示例库存",
          "defect": "INV-7",
          "build": "B2",
          "receipt": "发送1"
        }
      },
      "test": {
        "by": "test",
        "build": "B2",
        "environment": "临时库和独立浏览器",
        "isolated": true,
        "evidence": "复验记录2，刷新后仍为一件，重试后数量未增加",
        "results": {
          "刷新回查": "pass",
          "重复提交": "pass"
        }
      },
      "approval": {
        "by": "pm",
        "build": "B2",
        "decision": "close",
        "at": "2026-01-05",
        "evidence": "核准记录2",
        "limits": "未覆盖生产环境"
      },
      "feedback": {
        "to": "dev",
        "build": "B2",
        "receipt": "发送2",
        "ack": {
          "id": "研发确认2",
          "by": "dev",
          "action": "feedback",
          "round": 1,
          "project": "示例库存",
          "defect": "INV-7",
          "build": "B2",
          "receipt": "发送2"
        }
      },
      "sync": {
        "by": "dev",
        "build": "B2",
        "record": "文档提交C3",
        "readback": "总控回读验收表第7行",
        "consistent": true
      }
    }
  ]
}
```

## V5 核准与回执

- `approval.decision` 可用 `close`、`reject`、`defer`。独立测试通过后产品总控仍可拒绝，填写 `approval.reason` 并走 `return`。此时保留测试通过记录，不写 feedback 或 sync。暂缓时说明待决条件，保持待核准，不退回、不关闭。决定冲突须先核实。
- 每个发送回执与接收确认 ID 都要唯一。接收确认 `ack` 必须指明 id、by、action、project、defect、round、build 和 receipt。action 分别为 dispatch、return、feedback。按项目 ID 与缺陷编号、轮次、动作、接收人、构建及发送回执核对。历史文本确认可读，但只要仍有未经核对的文本确认就不算闭环。缺少原始记录不得编造。引用要包含可唯一定位的行号或子记录，空白差异不算新证据。
- 结构化校验不能证明记录真实。实际接收、测试结果与用户授权仍在原会话、工具回执和工程记录中分别核实。

## 其他路径

- 一份记录只对应同一项目、编号、核准范围和角色组合。用 `cases` 列出必须通过的原场景与回归项。每轮的 `build` 为实际受验版本或版本组合，不能用文档提交号替代。精确到构建、配置和环境，保留原失败版本。
- 每项结果取 `pass`、`fail` 或 `blocked`。缺项或受阻保持待验。确认产品失败时，写明 `test.actual`，由总控记录 `return`，字段与 `feedback` 相同。失败轮不写 `approval`。等待研发确认退回，收到新修复后在原编号的 `rounds` 末尾追加一轮。新轮 `failedBuild` 指向上轮失败构建，另填 `reason`、复现资料及新证据。失败记录不能覆盖。
- 核准后复发也追加新轮，使用实际复发构建。原轮保留关闭范围和回传状态，最新轮优先。回执、独立结果必须按动作和轮次分别引用。对于仅文档不同步、发送结果未知等情况，不重开产品缺陷。
- `requireQA` 为真时只能由指定独立测试执行。允许产品总控代验时可不填 `qa`，将 `requireQA` 设为假，`verifier` 和 `test.by` 填产品总控标识，`fallback` 说明原因与授权依据，不虚构 `dispatch`。必须由用户批准的环节仍按项目要求另行核对。
- 变更接收方、重分范围或出现相互矛盾的原始证据时，交总控人工核对。脚本不能代替判断。
