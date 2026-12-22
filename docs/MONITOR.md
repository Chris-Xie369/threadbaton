# CH-02 · 本地计数和提醒

[首页](../README.md) · [验收报告](evidence/CH-02.md) · [手动接棒](../templates/RESUME.md)

这一版接受整理好的本地事件。它不会监听聊天、读取客户端历史、发起网络请求、创建会话或转移写入权。使用 Python 3.9 及以上的标准库，在项目根目录运行。

## 与安装包共用策略

指定 `--project` 时，源码和安装包都按项目根目录的实际路径定位 `~/.local/state/threadbaton/projects/` 下的独立 SQLite 库。查询不建库，首次 set 或 reset 会建库，之后修改只更新策略行。使用同一个本机账户。项目改名或移动后路径会改变。

```sh
python3 -B -m threadbaton policy --project .
python3 -B -m threadbaton replay --project . examples/ch02.jsonl
```

回放读取策略后在临时库运行，保留原项目事件。持久记录可用 `record --project .` 和 `status --project .`。尚未建库时先执行 `init --project .`。修改只影响后续事件，不会重新发送已发过的提醒。下文的 `--db` 指向独立库，不能和 `--project` 同用。

## 看一次完整回放

```sh
python3 -B -m threadbaton replay examples/ch02.jsonl
```

每个非空输入行对应一个输出快照。回放用临时 SQLite 库，退出后自动清理。第 10 行出现 `prepare`，第 13 行才出现 `warn`。只看有动作的记录可在命令末尾加 `| grep -F '"actions":["'`。尝试其他策略可用 `replay --limit 2 --threshold 70 examples/ch02.jsonl`。

查看现有状态库保存的策略：

```sh
python3 -B -m threadbaton policy --db ~/.local/state/threadbaton/monitor.sqlite3
```

修改策略时使用 `set`，不提供的参数保持原值：

```sh
python3 -B -m threadbaton policy set \
  --db ~/.local/state/threadbaton/monitor.sqlite3 \
  --limit 3 --threshold 80
```

这只修改后续事件使用的策略，不会清除或重置已有压缩记录。建议在新的任务开始前调整，避免同一个任务中途改变判断口径。

输出中的 `compaction_round_limit` 是触发准备交接前需要确认的压缩完成次数，`context_window_threshold_percent` 是上下文窗口预警阈值。默认值分别为 2 和 75。

## 跨进程保留状态

下面用独立的临时目录体验重启。最后一条命令应显示计数 2、占用 79%、已经提醒。

```sh
DEMO_DIR="$(mktemp -d)"
DB="$DEMO_DIR/state.sqlite3"
python3 -B -m threadbaton init --db "$DB" --limit 2 --threshold 75
sed -n '1,5p' examples/ch02.jsonl | python3 -B -m threadbaton record --db "$DB"
sed -n '6,15p' examples/ch02.jsonl | python3 -B -m threadbaton record --db "$DB"
python3 -B -m threadbaton status --db "$DB" demo export A
```

同时省略 `--db` 和 `--project` 时，持久模式使用 `~/.local/state/threadbaton/monitor.sqlite3`。仅 `init` 创建数据库，默认权限为 0600，已有文件拒绝覆盖。阈值在初始化时设定，按库保存。切换策略可在另一库回放完整历史，避免给既有会话清零。不要把真实数据放进仓库。

## 输入约定

每行是一个 JSON 对象，完整案例见 [41 条演练事件](../examples/ch02.jsonl)。每条都要求 `workspace`、`task`、`root`、`kind`。前三项为稳定的本地别名。不同工作树使用不同 workspace，同一工作区的所有任务共用同一数据库。标识符限 1 至 96 个英文字母、数字、下划线、点或短横线，首字符不能是点。不要在标识符里放姓名、密码或路径。

`role` 默认为 root，子会话必须标为 child。适配器无法确认归属时不要省略该字段或猜测。压缩与读数共用同一主会话的采样序号 `seq`，正整数、可比较，依据采样时刻排序，不能按收到消息的顺序补号。调用方须按历史顺序提供完整压缩完成事件，允许重复投递和旧读数延迟到达。

| kind | 语义和附加字段 |
| --- | --- |
| start | 仅用于确定没有旧历史的新主会话。重复 start 不会重置计数 |
| resume / status | 恢复原会话或查询。无历史则标未知。恢复有缺口或分叉的历史不能当作 start |
| pre / failed | 开始压缩或压缩失败，不计次数。pre 需要 seq 才能判断是否临近超限 |
| compact | 只代表成功完成。提供稳定 id、seq、trigger（auto 或 manual）。同一完成必须使用相同三项，不能用对话轮次代替 |
| usage | 只接受 source 为 window 的当前可用窗口占比 percent，范围 0 至 100，须有 seq。可选 expected 是下一步额外占用的百分点，含所需余量 |
| checkpoint | 任务级检查点。ref 是本地记录代号，revision 是递增正整数。旧版本不能覆盖新版。正文由用户或助手在本机另存 |
| pause / cancel / finish / revoke | 整个任务停止发出新提醒，继续保留事实计数。恢复会话不会恢复任务授权。本阶段没有自动解除停止的入口 |
| reserve / release | 演练程序争用或释放工作区登记。SQLite 保证同库同工作区只能有一个持有者，只有持有者可释放。不会启动或停止任何进程 |

## 如何读结果

- `actions` 只列这次新触发的提示。`prepare` 会留下含压缩序号和当时检查点代号的草稿标记。助手仍要根据实际文件和最新要求填写[交接模板](../templates/HANDOFF.template.md)。`warn` 表示新读数到线，`warn_early` 表示预计下一步越线，`request_safe_pause` 提醒在安全点暂停。三种预警共享一次提醒，程序不会拦截宿主。
- `draft` 保留准备时的标记，`checkpoint` 为任务最新记录。两者可能不同。交接时先核实最新记录。`warned` 表示已生成预警，不能证明有人收到。输出中断后先查 status。
- `count` 是确认完成的次数，`overruns` 是超过设定次数的实际次数。`percent` 为最新有效读数。null 表示未知，不能当成 0。`created` 始终为 0。
- `mode` 为 observe 时只观察，ignored 表示忽略子会话，stopped 表示用户已停止任务。manual 时看 reason 并按[手动流程](../templates/RESUME.md)接手。slot 为 busy 时先找已有登记方，即使 held 也不代表获得写入许可。
- 旧读数标为 stale，重复完成标为 duplicate。无法确认读数顺序、口径或数值时清空占比，等待新样本。压缩缺失身份或完成事件互相冲突时，该主会话的计数持续未知，不能靠下一条通知自动补齐。若上游静默丢事件，本程序无法自行发现，应停用该来源并核对可信历史。
- 状态库损坏、缺失或无法访问时返回 storage_unavailable，不会重建。保留原件，用可验证历史在新位置恢复，否则只手动接手。每条记录独立提交。输入格式错误、数据库不可用时退出码为 2，先前提交仍在。正常回放即使包含降级场景也可返回 0，请逐行核对 mode 与 reason。
