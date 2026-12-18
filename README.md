# dsh-tripo3d — 在 DeepSeek Harness 对话里直接建 3D 模型

A DSH plugin + skill that turns chat into Tripo 3D models and delivers editable Blender `.blend` projects.

一个本地 DSH 插件 + Skill：把 **Tripo 3D** 接到 **DeepSeek Harness（DSH）** 的对话界面里，让游戏建模师只需描述需求，剩下的提示词、Tripo 操作、积分核对和 Blender 工程交付由 Agent 完成。

![dsh-tripo3d 项目宣传图](docs/promo-banner.png)

**1:1 宣传图组（四张）**：[总览](docs/promo-squares-overview.png) · [01 封面](docs/promo-01-cover.png) · [02 DSH 开关](docs/promo-02-dsh.png) · [03 Tripo 工作台](docs/promo-03-tripo.png) · [04 Blender 实机（雷兹高模）](docs/promo-04-blender.png)

## 功能

- **对话界面左上角开关**：位于主对话区顶部标题左侧（不属于左侧边栏），显示 `Tripo 3D OFF / ON`。
- **打开开关**：
  1. 状态持久化到 `$DSH_HOME/tripo3d/state.json`；
  2. 自动在内置浏览器打开 `https://studio.tripo3d.com/event`（活动页），未登录时唤起 Tripo 的登录对话框（已登录则直接显示活动页）；
  3. 在后续交互中向 Agent 注入「Tripo 3D 建模模式已开启」系统提示。
- **关闭开关**：立即恢复普通模式，不关闭浏览器页面。
- **`tripo-3d` skill**：开启时把任何 3D 建模请求都按固定工作流交给 Tripo 3D：
  - 先按提示词公式把需求变成 45–75 词的英文 Tripo prompt（单主体、清晰轮廓、材质/配色、资产约束）；
  - 在 `studio.tripo3d.com` 工作台中使用「模型 → 笔图标（文字生 3D）」或上传参考图；
  - 模型档位由 Agent 自主选择、优先保证质量：普通资产默认 **H3.0（35）**；人物/角色/精细资产用 **H3.1（50）**；H3.5 预览版（65，原价 135）只在必要时用；智能网格 P2.0（100）不作为默认；
  - 读「生成模型 N」的当前价（带删除线的原价不算）确认积分后才点击，不刷抽卡；额外重试/高成本操作先告诉用户；
  - 下载 GLB/FBX 后用 Blender 生成自包含 `.blend`（贴图打包、独立资产集合、Studio 相机与灯光、元数据、重新打开验证、预览图）；
  - 最后用 DSH 的 `present` 把 `.blend` 与预览图呈现在对话里。
- **两个 Agent 辅助工具**：
  - `tripo3d_status` — 查询开关、skill、Blender 和内置浏览器状态；
  - `tripo3d_open_browser` — 重新打开/唤起 Tripo 活动页或生成页。

## 安装（DSH Desktop）

已在 **DSH 0.2.0-rc.2、Windows 11、Blender 5.2.0 LTS** 上验证。核心包由宿主提供，本插件只需要 Node.js 内置模块，不需要额外 npm 依赖。

> 下面以 Windows + DSH Desktop 为例；`<仓库路径>` 指克隆后的 `dsh-tripo3d` 目录。

1. **克隆仓库**：

   ```powershell
   git clone https://github.com/pher9527/dsh-tripo3d.git
   cd dsh-tripo3d
   ```

2. **把插件包加入 desktop profile**：

   在 `~/.dsh/profiles/desktop/package.json` 的依赖中加入本仓库的 `link:` 绝对路径，并把 `dsh-tripo3d` 加入 `dsh.profile.bundles`。例如：

   ```jsonc
   {
     "dependencies": {
       "dsh-tripo3d": "link:C:/path/to/dsh-tripo3d"
     },
     "dsh": {
       "profile": {
         "bundles": ["...", "dsh-tripo3d"]
       }
     }
   }
   ```

   如果环境里有 DSH CLI，也可以尝试：

   ```powershell
   dsh plugin --profile desktop add "link:<仓库路径>"
   ```

   > 部分版本的 CLI 在插件已存在于依赖中时不会自动补写 `dsh.profile.bundles`，需要手动追加。

3. **在 profile 的 `cordis.patch.yml` 中挂载 Host 插件行**：

   在 `~/.dsh/profiles/desktop/cordis.patch.yml` 追加：

   ```yaml
   # dsh-tripo3d Host 插件行
   - insert:
       - id: dsh-tripo3d-host-v5
         name: dsh-tripo3d/host
   ```

   `dsh-tripo3d/host` 来自本包 `package.json` 的 `"./host": "./lib/host-v5.js"` 子路径导出。不要写成 `file:///.../lib/host-v5.js`、`C:/.../lib/host-v5.js` 或其他文件绝对路径：DSH 0.2.0-rc.2 会把这类文件和 bundle 的裸包名根行都解析到同一个包，启动时抛出 `resolves from multiple active Loader sources` 并拒绝启动。

   bundle 自带的 `cordis.patch.yml` 只插入一个 inert 根包行，用于让 DSH 扫描 `lib/client.js`；Host 部分（状态、内置浏览器、系统提示、`tripo3d_*` 工具）由上面这一行子路径行加载。不要同时保留第二条 dsh-tripo3d host 行。

   **从 v1.0.0 升级**：把已有 host 行的 `name` 从 file URL / 绝对路径改成 `dsh-tripo3d/host`，并确认没有其他 dsh-tripo3d host 行；重启 DSH 即可。

4. **安装 skill**：

   ```powershell
   New-Item -ItemType Directory -Force "$HOME\.dsh\skills" | Out-Null
   Copy-Item -Recurse -Force ".\skills\tripo-3d" "$HOME\.dsh\skills\tripo-3d"
   ```

   如果 skill 列表还没显示 `tripo-3d`，重启 DSH 或在 Skill 管理器中刷新。

5. **重启 / 刷新 DSH**，确认对话界面左上角出现 `Tripo 3D` 开关，并确认系统提示中出现建模模式规则。

### 前置条件

- DeepSeek Harness Desktop（本项目按 0.2.x 的插件模型开发）。
- 能够使用 DSH 内置浏览器（Electron browser provider）。
- 本机安装 Blender；本机验证版本为 **5.2.0 LTS**。
- 有自己的 Tripo 3D 账号（`studio.tripo3d.com`）。登录和扫码由用户本人完成，插件不会保存或代填账号密码。

## 目录

```
dsh-tripo3d/
├─ package.json
├─ cordis.patch.yml          # bundle：inert 根包行；Host 行在 profile 里用 dsh-tripo3d/host
├─ lib/
│  ├─ root.js                # 包根行（inert）
│  ├─ host-v5.js             # Host：状态/路由/浏览器/系统提示/工具（.com/event）
│  └─ client.js              # Client：对话页左上角开关（conversation.header.leading）
├─ skills/tripo-3d/
│  ├─ SKILL.md               # Tripo 建模工作流
│  ├─ references/
│  │  ├─ prompt-playbook.md  # 分类型提示词模板、档位决策、失败模式
│  │  └─ tripo-studio-ui.md  # .com 站点 UI、选择器与 DOM 片段
│  └─ scripts/
│     ├─ tripo_to_blend.py          # Blender 导入/打包/预览/验证
│     └─ collect_latest_model.py    # 找最近下载的 .glb/.fbx/.zip 并解压
├─ docs/                     # 宣传图（16:9 横幅 + 1:1 系列）
├─ promo/                    # 宣传图合成脚本与截图素材
├─ LICENSE
├─ .gitignore
└─ README.md
```

## 使用方式

1. 刷新 DSH 页面（如果左上角还没出现 `Tripo 3D` 开关）。
2. 点击左上角的 **Tripo 3D** 开关。内置浏览器会打开 `studio.tripo3d.com/event`；未登录时弹出 Tripo 登录窗。首次使用时请在登录窗内完成微信扫码登录（由你本人扫码）。登录状态在内置浏览器窗口间共享。
3. 保持开关为 ON，直接对 Agent 说需求，例如：
   - “做一把赛博朋克风格的日式长刀，红色缠绳刀柄，游戏用。”
   - “做一个戴红围巾的 Q 版小骑士，手持短剑，后面可能绑定。”
4. Agent 会在对话中给出 Tripo prompt、实际消耗积分，并用 `present` 交付 `.blend` 与预览图。
5. 不用时把开关关掉即可。

### 关于内置浏览器窗口

DSH Desktop 的内置浏览器由独立窗口承载。开关自动弹出的是 Host 的**登录/活动窗**；Agent 用 `dsh_browser_*` 操作时使用的是本任务的**工具窗**。两者是同一内置浏览器的不同窗口，共享登录 Cookie，但可能同时存在、各自停留在不同页面。因此 skill 会先在工具窗打开生成页并检查登录状态；如果工具窗还显示未登录，先刷新，必要时请用户在工具窗里再登录一次。

## 常用命令与验证

```powershell
# 查看开关状态（DSH 运行时，无需额外登录）
Invoke-RestMethod http://127.0.0.1:19387/dsh-tripo3d/state

# 单独验证 Blender 转换脚本（任意 GLB / GLTF / FBX / OBJ / STL）
blender --background --factory-startup `
  --python ".\skills\tripo-3d\scripts\tripo_to_blend.py" -- `
  --input "<model.glb>" --output "<out.blend>" --preview "<preview.png>" --report "<report.json>"
```

`tripo_to_blend.py` 会：

- 把模型移到 `Tripo · <name>` collection，创建 `Studio` 相机/三盏 Sun 灯；
- 打包贴图，生成 1024×1024 EEVEE 预览图；
- 写入 Tripo 元数据（模型、积分、Prompt、任务 URL 等）到场景自定义属性与 `Tripo_Info` 文本；
- 保存并重新打开 `.blend` 做校验，输出 `TRIPO_BLEND_RESULT` JSON。

## 已验证

- DSH 0.2.0-rc.2 下 Host 插件加载正常：`GET /dsh-tripo3d/state`、`tripo3d_status`、`tripo3d_open_browser` 均可用。
- Client 开关显示在对话区左上角，OFF → ON 会写入状态并在系统提示中注入 `[Tripo 3D 建模模式：已开启]`；Client 会把当前会话 ID 传给 Host，用于绑定浏览器会话。
- 开关为 ON 时 Host 会打开 `https://studio.tripo3d.com/event`。`.com` 站点的登录窗是微信扫码弹窗（第一屏无 input），检测文案已按 `欢迎使用 Tripo` / `微信登录` 适配。
- 在 `https://studio.tripo3d.com/workspace/generate` 实测：笔图标切文字模式、textarea `描述你想生成的模型...`、`T-姿势`、默认 `高精度模型`；视觉价格为 H3.5 预览版 65（原价 135 删除线）/ H3.1 50 / H3.0 35 / H2.5 35；智能网格 P2.0 100（`Trial x2` 时当前价 0）；已登录时模型私密性默认为 `仅分享`。
- `tripo_to_blend.py` 已在 Blender 5.2.0 LTS 上用示例 GLB 与一次 H3.1 角色高模完整验证：1,998,128 三角面、1,036,041 顶点、4096×4096 单张贴图、重新打开验证通过。
- **v1.0.1 修复（2026-12-18）**：DSH 0.2.0-rc.2 上，bundle 的裸包名根行与 profile 里指向 `lib/host-v5.js` 的文件路径行会把 `dsh-tripo3d` 解析到同一个包两次，启动约 30–90 秒后崩溃，日志报 `resolves from multiple active Loader sources`。修复：`package.json` 增加 `"./host": "./lib/host-v5.js"` 导出，profile 的 Host 行改用子路径说明符 `dsh-tripo3d/host`；子路径行被 client-module 扫描跳过，不再产生第二个包源。修复后监控 3 分钟无新崩溃日志，DSH 进程保持存活。
- 已知限制：本仓库只在 Windows 上的 DSH Desktop 实测过。未登录时自动点击「注册/登录」的路径已按 `.com` 文案实现，但验证账号一直保持登录，该自动点击路径建议首次安装时人工确认一次。
- 价格与页面结构以 `studio.tripo3d.com` 当前页面为准；skill 会要求 Agent 每次点击「生成模型 N」前重新核对当前档位与积分。

## 许可与第三方素材

- 本仓库的代码、skill 文本与原创文档采用 **MIT License**（见 [LICENSE](LICENSE)）。
- `docs/`、`promo/` 中的 DeepSeek Harness、Tripo 3D、Blender 界面截图，以及《无畏契约》雷兹（Raze）相关形象仅用于功能与效果展示；其版权归各自权利人所有，不属于 MIT 许可范围。请在再分发时遵守对应平台与权利人的条款。
