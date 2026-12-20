# ThreadBaton 离线试用版

仅用于本地演练。需要 Python 3.9 以上和 Git 2.28 以上，使用 Python 标准库。已测 macOS。无全局安装、Hook、网络请求或常驻进程。目录内包含通用 Skill、交接模板、手动接手提示、离线提醒和故障模拟。未包含真实客户端演练脚本。

## 安装和试用

从源码根目录运行 `python3 -B scripts/local_copy.py ../threadbaton-local`，将清单内的文件复制到不存在的新目录。进入该目录，按下列命令运行。已有离线副本可直接进入目录运行。

```sh
python3 -B scripts/drill.py simulate
python3 -B -m threadbaton replay examples/ch02.jsonl
python3 -B scripts/relay_demo.py
```

第一条命令在临时目录模拟交接，第二条回放两次压缩及 75% 预警，第三条注入自动交接故障。它们不读取日常会话，也不自动创建新会话。模拟器不证明你的实际宿主可安全自动接手。

实际需要交接时，把 [Skill](../skills/threadbaton/SKILL.md) 交给助手阅读，按[通用规则](../templates/RULES.md)把[记录](../templates/HANDOFF.template.md)保存在项目外的私有位置，向新会话提供[分段提示](../templates/RESUME.md)。不注册全局 Skill。

## 停用与卸载

命令结束即停用。确认目录内没有另存的工作后，仅移除上述新建副本。三个试用命令都自动清理临时状态。若另行使用 `init` 或 `record`，先确认自己的数据库位置，按需另作备份或删除。交接记录和用户项目始终由用户保管。

当前源码未附开源许可证，未授权公开分发。离线副本仅供本地核验，公开发布和许可证由所有者另行决定。
