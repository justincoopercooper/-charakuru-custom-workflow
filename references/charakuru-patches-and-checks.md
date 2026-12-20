# Charakuru v2.0 定制改动清单（哪些要改、哪些别动）

本文说明在本机把官方 `nanocle/Charakuru` v2.0.0 改造成「**GPT Image Playground / Google Flow 双生图后端 + Tripo 国际版 MCP + Steam Blender 5.3.1**」工作流时，究竟需要动哪些地方。

## 一、**不需要**修改官方源码的文件

遵循 `D:\charakuru\AGENTS.md` 原则，以下官方文件全部保持原样（确保未来覆盖升级 `D:\charakuru` 不产生冲突）：

| 官方位置 | 为什么不用改 |
| --- | --- |
| `D:\charakuru\server-jobs.mjs` | 已支持用户环境变量 `BLENDER`；已设为 `E:\steam\steamapps\common\Blender\blender.exe` |
| `D:\charakuru\scripts\register-images.mjs` | 原生支持 PNG/WebP/JPEG 自动转 PNG、保留透明底或纯色底、`images` + `threeViews` 入库 |
| `D:\charakuru\scripts\tripo-project.mjs` | 原生支持 `analyze` / `overview` / `classify` / `prepare` / `references` / `assemble` |
| `D:\charakuru\scripts\agent-session.mjs` | 已自动探测 `8766–8775` 端口，完美兼容当前 `8767` |
| `D:\charakuru\skills\*`（8 个内置 Skill） | 官方请求命令会自动读取，直接保留；定制规则由本全局技能外置接管 |
| `D:\charakuru\start-windows.cmd` | `8766` 被占用时 `scripts/launch.mjs` 会自动顺延到 `8767` |

## 二、需要修改/确认的**配置项**（一次性）

| 配置项 | 当前状态 | 具体怎么改 |
| --- | --- | --- |
| **用户环境变量 `BLENDER`** | ✅ 已完成 | `E:\steam\steamapps\common\Blender\blender.exe`（旧终端/Codex 桌面端需重启读取） |
| **Tripo MCP（Codex）** | ✅ 已注册并 OAuth 连通 | 端点 `https://msapi.tripo3d.ai/mcp`；换号执行 `codex mcp logout tripo; codex mcp login tripo` |
| **Tripo MCP（Claude Code）** | ⚠️ 已注册，未登录（按需） | 若以后切到 Claude Code：终端运行 `claude`，输入 `/mcp` → `tripo` → **Authenticate** |
| **工作台首次设置（`http://127.0.0.1:8767/app/`）** | ⏳ 待你在浏览器里选 | 语言选 `简体中文`；智能体选 `Codex`（或 `Claude`）；若选 `Claude`，图像生成方式选 `自定义（custom）` |
| **Tripo 账号套餐确认** | ⏳ 待你在官网核对 | 登录 `https://studio.tripo3d.ai/`，确认当前个人账号为 **Pro 及以上**（`tripo_uv_unwrap` 硬门槛）且剩余积分 **>= 500** |
| **GPT Image Playground 参数核对** | ✅ 已检测到 `gpt-image-2.6-sunburst` | 保持桌面端运行；出图前确认 `2048x2048` + `--transparent` + `png` |
| **Google Flow 登录态** | ⏳ 用 Flow 时确认 | 提前在浏览器登录 `https://labs.google/fx/tools/flow`；准备 1:1 比例出图 |

## 三、每次跑角色时必须加上的**流程定制检查**

这几条不是改代码，而是执行对应步骤时的强制检查项：

1. **在请求里显式声明生图方式与 3D 通道**（粘贴工作台请求后补一句即可）：
   - 生图：`生图走 GPT Image Playground（2048x2048 透明底）` 或 `生图走 Google Flow（纯白/浅灰底）`
   - 3D 通道：`3D 走 Tripo MCP` / **`3D 走 Tripo 网页版 + 本地 FBX（orientation [0,0,0]）`** / **`3D 走本地 Blender 免费平替`**（详见 [tripo-web-and-local-fallback.md](./tripo-web-and-local-fallback.md)）
   - 若多角色之间要换 Tripo 网页账号：先结束当前角色的 FBX 下载，手动退出旧号并登录新号后再跑下一角色。
2. **第 2 步「正面先审」**：先只生成 `head-front` 和 `body-front`，确认真正面、闭口中性、T-pose 与鞋间隙合格后，再批量生成剩余 6 张 + 三面图 3 张。
3. **第 4 步 `materials` 分类检查（防漏刘海绑骨）**：
   - 在运行 `node scripts/tripo-project.mjs <CHAR> overview` 后、写 `classify.json` 之前，**重点看前额刘海与鬓角是否独立于脸部/头壳**；
   - 如果网格本身已分离且需要摇晃，必须把刘海/侧发纳入 `springGroups`（`kind: "hair"`）；
   - 如果刘海与头壳/脸部网格粘连，按官方规则停下来出示 `overview` 截图问用户：接受固定、回 Blender 尝试切分，还是重抽头部白模。
4. **第 5 步 `rig` 完成后检查**：
   - 核对 `rig.mjs finish` 返回的 `warnings` 与摆动测试截图，明确告诉用户「刘海/后发/裙摆/饰品」各自是否成功加上物理骨。
5. **如果你后续拿到视频 UP主魔改包（`Charakuru 2.0-朝忆纯享版.zip`）**：
   - 解压到**新目录**（如 `D:\charakuru-mod`），不要直接覆盖 `D:\charakuru`；
   - 魔改包同样会自动读取用户环境变量 `BLENDER` 和 `%APPDATA%\Charakuru\characters` 数据目录，本技能中的双生图后端和避坑检查依然适用。
