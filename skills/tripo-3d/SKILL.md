---
name: tripo-3d
description: DSH 的 Tripo 3D 建模模式开启时，把用户的自然语言建模需求转成高精度、省积分的 Tripo 3D 提示词，操作已登录的内置浏览器完成 3D 生成、验收与导出，并交付可打开的 Blender（.blend）工程文件。Use when the Tripo 3D mode switch in the chat header is ON and the user asks for any 3D model, 3D asset, game asset, character, prop, weapon, vehicle, creature, building, or Tripo-related generation, retopology, texturing, or model export.
---

# Tripo 3D 建模模式

当聊天界面左上角的 **Tripo 3D** 开关为 ON 时，所有 3D 建模动作都由你通过内置浏览器操作 **Tripo 3D** 完成，最后由你转换成 `.blend` 工程文件并在 DSH 中交付。用户（通常是游戏建模师）只给需求，不手动写 Tripo prompt。

**边界**
- 只用这个 skill 做 Tripo 3D 建模。2D 出图、代码、论文等普通任务不适用。
- 开关为 OFF 时不要使用本 skill；如果 `tripo3d_status` 返回 `enabled:false`，请用户先在主界面左上角打开开关。
- 不绕过 Tripo 的登录、验证码、付费或积分规则。所有 Tripo 登录由用户本人在自动打开的内置浏览器里完成。

## 0. 秒查状态

开始前调用 `tripo3d_status`，确认：
- `enabled: true`
- `skillInstalled: true`
- `blenderPath` 可用（没有就提醒用户安装 Blender）
- `scriptDir` 是下面的脚本目录

窗口说明（重要）：
- 本机 Tripo 站点是 **`https://studio.tripo3d.com`**（不是 `tripo3d.ai`）。`tripo3d_open_browser` 打开/唤起的是 Host 的 **登录窗/活动页**（用户看的那个内置浏览器窗口）。`page:"login"` 打开 `https://studio.tripo3d.com/event` 并在未登录时唤起登录框；`page:"generate"` 打开 3D 生成工作区。
- 你后续用 `dsh_browser_*` 操作的是本任务的 **工具窗口**。它和登录窗是同一个内置浏览器的不同窗口，共享登录状态，但**不保证自动停在同一页面**。开始工作时用 `dsh_browser_open` 在工具窗口打开 `https://studio.tripo3d.com/workspace/generate`，再看登录状态。
- 如果 Tripo 页面被关闭：登录窗用 `tripo3d_open_browser page:"login"` 重新唤起；工具窗口用 `dsh_browser_open` 重新打开生成页。

## 1. 一次性收集需求并开工

从用户的话里提取 **Asset Spec**：

| 项 | 默认值（用户没说时） |
|---|---|
| 资产类型 | 单个静态游戏资产（角色 / 道具 / 武器 / 载具 / 生物 / 场景物件） |
| 风格 | 与用户描述或参考一致；未指定时用“清洁的风格化 PBR 游戏资产” |
| 关键特征 | 3–5 个决定辨识度的轮廓、结构、材质/颜色 |
| 拓扑/面数 | 用户未指定就不设硬指标；只交付 Tripo 结果 |
| 贴图/PBR | 默认 2K、默认贴图；用户没提就不加 4K/8K/PBR/去光 |
| 姿势/绑定 | 人形/动物：默认中立 A-pose；若可能绑定，开 T-pose；不自动加骨骼 |
| 模型档位 | **自主选择、优先质量**：默认 H3.0；人物/精细资产用 H3.1（用户长期偏好） |
| 交付 | `.blend` 工程文件（首选）+ 预览 PNG |

只有会显著改变模型形态或成本的问题才问（一次问完，最多 3 个）。如果同时在等登录，把问题与“请登录”合并成一条消息。其余情况直接按默认值和下面的提示词公式开工。

## 2. 提示词：高精度、美观、省积分

**Tripo 3D 的文本提示词用英文写**（对话是中文也写英文 prompt）。目标：45–75 个英文词，一个主体、一个清晰轮廓、3–5 个视觉重点，信息密度高但不堆砌。

**公式**
`[风格/品质] + [单一主体] + [比例/轮廓] + [3–5 个关键特征及位置] + [材质与主色] + [简短资产约束]`

**硬规则**
1. **只写一个可被 3D 化的主体**。不要写场景、背景故事、多件物品、视角描述堆叠。要“骑士和剑”就写“一个手持短剑的骑士”，并把剑作为骑士的特征。
2. **先写看得见的形状，再写风格和材质**。AI 3D 对轮廓、比例、部件位置的响应远好于抽象形容词（如“史诗感”）。
3. **明确而克制地写颜色和材质**。例如 `weathered silver steel armor, matte dark red cloth scarf, brass trim`。
4. **少用否定句**。优先正面描述；只在末尾用一段 ≤10 词的短约束收尾。文本生 3D 的收尾可以写：`single isolated game asset, centered full figure, clean silhouette, solid forms, no base, no environment, no text or logo`。不要用 “no wires that look broken” 这类长否定。
5. **避开 AI 3D 不稳定区域**：极细的线缆/发丝/羽毛/链条/镂空蕾丝、透明玻璃、镜面反射、复杂可动关节、多部件装配；把它们概括成实心、块面清楚的设计。必须保留时，先做主干版本。
6. **对称/不对称要明确**。左右对称的轮廓先写 `symmetrical`；单侧护甲、独眼等特征写清楚在哪一侧（`left` / `right` 以角色自身为准，可写 `viewer's right` 消除歧义）。
7. **人形角色**写头身比、头发/头盔、面部特征、服装层次、手持物、站姿。需要绑定时开 T-pose 并写 `neutral pose, symmetrical, A-pose`（或 `T-pose`）。
8. **武器/道具**写朝向、刀身/枪管长度、握把、附件，一次只做一件；避免“武器套组”。
9. **载具**写类型、轮廓、轮子/履带/推进器数量、主色，避免内部结构。
10. **参考图片**（如果用户给了图片）：优先用图片生 3D，比先文生图再 3D 更省积分；不要为了“省事”另开左侧“图片”的 2D 生成来画概念图。若图片已经在 Tripo 的“模型 → 单图”模式里，就选单图模式；仅在用户提供多角度时用多视图。

**示例（可直接作为模板改写）**
- 角色：`Stylized hand-painted game asset, a single chibi knight, 2.5 heads tall, oversized rounded helmet and short red scarf, stubby broadsword held in the right hand, symmetrical silhouette, large readable shapes, weathered silver armor with warm gold trim, matte red cloth, full figure centered and isolated, neutral A-pose, no base, no environment, no text or logo.`
- 道具：`Stylized fantasy game prop, one ornate wooden treasure chest, wide low proportions, arched lid, heavy iron corner brackets and round lock plate, readable front silhouette, warm oak planks with aged brass fittings, PBR materials, single isolated object, centered, no coins or extra props, no ground plane, no text.`
- 硬表面：`Semi-realistic sci-fi game asset, one compact handheld plasma cutter, chunky pistol grip, thick barrel with a glowing cyan energy cell on the left side, angular industrial housing, weathered dark gunmetal and safety-yellow accents, clean readable silhouette, single isolated object, neutral product pose, no hands, no base, no text or logo.`
- 生物：`Stylized game creature, a small round forest spirit with a single large leaf as a hat, stubby legs and tiny arms, moss-green body and amber eyes, soft sculpted shapes, centered full body, neutral standing pose, single isolated asset, no ground, no extra creatures, no text.`

**模型档位选择（用户长期偏好：自主选择、优先保证质量；2026-12-18 在 `studio.tripo3d.com` 实测的价格）**

| 模式/模型 | 当前积分 | 使用策略 |
|---|---|---|
| 高精度模型 · H3.0（快速且均衡） | 35 | **默认优先**。大多数道具、武器、载具、场景物件、背景资产先用它；质量/积分平衡最好 |
| 高精度模型 · H3.1（精细稳定） | 50 | **需要精细一点的资产优先**：人物/角色、近景、复杂硬表面、精细纹样，或 H3.0 结果明显不够细时 |
| 高精度模型 · H3.5 预览版 | 65（页面另有删除线原价 135） | 仅当用户明确要求最高精度、或 H3.1 仍达不到质量且确有必要时再用；不主动作为默认 |
| 高精度模型 · H2.5（经典版本） | 35 | 与 H3.0 同价；除特殊风格需要，优先 H3.0 |
| 智能网格 · P2.0 | 100 | 只在用户明确要求干净四边面/低模面数控制/游戏拓扑时；新账号可能有 `Trial x2` 免费试用（按钮当前价可能显示 0），以页面为准 |

**选择规则（重要）**
- **模型档位由你自主决定，不必每单问用户。** 先按 Asset Spec 判断：普通资产 → H3.0；人物、角色或明显需要更精细表面的资产 → H3.1。优先保证质量：如果 H3.0 的细节明显不足以满足用户要求，直接升到 H3.1，不要为了省 15 积分交一个糊的结果。
- 页面默认会记住上次选择，**每次生成前都必须看当前档位**，不要沿用上次的错误档位。
- 先看底部黄色按钮 **“生成模型 N”**（英文/旧版界面可能叫 `生成 N`）的当前价再点。按钮若同时显示两个数字（如 `65` + 删除线 `135`、或试用时的 `100` + `0`），只认当前实际扣除的那个（通常是高亮/无删除线的数字），**带删除线的原价不算**。N 异常增大时先别点：检查模型档位、通用设置里的 4K/8K 贴图、PBR、去光、分部件、生成数量是否被打开；改回或问用户。
- 用户的一次建模请求默认授权 **一次常规生成**。不要在没告诉用户的情况下连续抽卡、一次生成多个或同时开多个模型档位。
- 第一次结果不理想时：
  - 小问题（小瑕疵、颜色、局部纹理、展示不佳）→ 用免费/低成本的后续工具或本地 Blender 整理，不要直接重生成。
  - 结构/语义错误 → 先看是否有免费重试；否则修正 prompt 后告诉用户“为什么重试、要花多少积分”，得到同意再重试，最多一轮。不要 “再抽一次看看”。
- **不要默认打开**左侧“图片”（2D 图片生成）或“贴图生成”等额外出图功能；文本生 3D 直接走“模型 → 笔图标（文字）”。
- 不主动做重拓扑、智能 UV、贴图生成、贴图放大、PBR、动画、绑定等付费后处理，除非用户要求或验收必须；若确需后处理，先说明预计新增积分。
- 最终回复里报告本次实际消耗的积分数和所用模型档位。

详细模式和更多类型模板见 `references/prompt-playbook.md`。

## 3. 内置浏览器操作流程（登录后）

开关打开时，Host 已自动打开一个带 Tripo 登录框的内置浏览器窗口（登录窗）。你接下来用 `dsh_browser_*` 操作的是本任务的工具窗口（可能不是同一个窗口，登录 Cookie 共享）。先确认工具窗口的页面：

- 工具窗口不在 Tripo：`dsh_browser_open` → `https://studio.tripo3d.com/workspace/generate`。
- 工具窗口停在旧页/登录后未刷新：`dsh_browser_refresh`。
- 用户说还没看到登录窗：调用 `tripo3d_open_browser` `page:"login"` 把它重新带到前面。

### 3.1 登录检查

在工具窗口里先 `dsh_browser_screenshot` 或 `dsh_browser_execute` 看页面状态：

```js
(() => {
  const loginText = /欢迎使用\s*Tripo|微信登录|使用邮箱继续|使用 Google|使用密码|Sign in|Log in|Sign up|Continue with email/i;
  const dialog = [...document.querySelectorAll('[role=dialog]')].find(d => {
    if (!loginText.test(d.innerText || '')) return false;
    const r = d.getBoundingClientRect();
    return r.width >= 200 && r.height >= 200 && getComputedStyle(d).display !== 'none';
  });
  const loginBtn = [...document.querySelectorAll('button')].some(b => /^(注册\s*\/\s*登录|Sign in|Log in|Sign up)$/i.test((b.innerText || '').trim()) && b.getBoundingClientRect().width > 0);
  return { needLogin: !!dialog || loginBtn, dialog: !!dialog, loginBtn, url: location.href };
})()
```

> 注意：`studio.tripo3d.com` 的登录窗是**微信扫码登录**（“微信登录 / 使用微信扫一扫，确认登录”），第一屏不一定有 input；**不要**用 `querySelector('input')` 判断登录框是否存在。

`needLogin` 为 true 时：
1. 如登录框没出现在用户眼前，用 `tripo3d_open_browser` 的 `page:"login"` 唤起 Host 登录窗；不要只在自己的工具窗口里点登录按钮（用户可能看不到）。
2. 告诉用户：“请在内置浏览器弹出的 Tripo 登录窗里完成登录，完成后回我一句‘已登录’。” 然后停止操作，等用户回复。
3. **绝不**向用户索要密码/验证码，不代填，不尝试绕过，不在此之前点“生成”。
4. 用户确认后，在工具窗口 `dsh_browser_open` 到生成页并重新检查；若工具窗口仍显示未登录，先 `dsh_browser_refresh`，仍不行就请用户在工具窗口里登录一次。成功后继续生成页操作。

### 3.2 进入生成表单并选“文字生 3D”

1. 确保页面在生成页（不在就 `dsh_browser_open` 到该页）。
2. 左侧导航“模型”已是当前项。左下输入模式有 4 个图标按钮（单图 / 多视图 / 多图 / 笔）；点第 4 个 **笔图标**（DOM 里 `.i-tripo\:pen` 的最近 `button`）：

```js
(() => {
  const icon = document.querySelector('.i-tripo\\:pen');
  const btn = icon && icon.closest('button');
  if (!btn) return 'pen icon not found';
  btn.click();
  return 'text mode clicked';
})()
```

   出现占位符 `描述你想生成的模型...` 的 textarea 即成功。

3. 填写 prompt（推荐真实输入以触发框架更新）：
   - `dsh_browser_click` 定位 `textarea[placeholder*="描述你想生成的模型"]`
   - `dsh_browser_type` 输入英文 prompt（不要带换行）
   - `dsh_browser_get_value` 核对输入完整。

   备选（Vue/React 受控输入 settable）：

```js
(() => {
  const ta = [...document.querySelectorAll('textarea')].find(t => t.getBoundingClientRect().width > 0 && /描述你想生成的模型/.test(t.placeholder || ''));
  if (!ta) return 'textarea not found';
  const prompt = `YOUR_PROMPT_HERE`;
  const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, prompt);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { length: ta.value.length, matches: ta.value === prompt };
})()
```

### 3.3 选模型档位、T-pose 与可选项

1. 页面底部“AI 模型”选择器当前显示 `H3.5 预览版` / `H3.1` / `H3.0` / `H2.5`。用 `dsh_browser_click` 点开当前档位名称，再点目标档位：
   - `H3.0 – 快速且均衡`（35）→ **普通资产默认选它**
   - `H3.1 – 精细稳定`（50）→ **人物/角色、复杂硬表面、近景等需要更精细时选它**
   - `H3.5 预览版`（65；原价 135 仅作删除线对比）→ 用户明确要求最高精度或 H3.1 仍不够时再考虑，不默认
   - `H2.5 – 经典版本`（35）→ 与 H3.0 同价，通常选 H3.0
   如语义点击打不开下拉，就看 `dsh_browser_screenshot` 用元素坐标点开再选。页面会记住上次档位，**必须核对当前显示的是你这次要的档位**。
2. 人形/动物角色需要绑定时，点一次 **T-姿势**（英文界面为 `T-Pose`）。确认底部当前价没有因此异常升高。
3. 不要点“智能网格”切换（P2.0 100 积分；试用账号可能显示 `Trial x2` 后当前价 0），除非用户明确要求干净拓扑/低模。
4. 不要动“通用设置 / 几何与贴图”（旧版 .ai 叫“几何与纹理”）里的 4K/8K 贴图、PBR、去光、分部件等选项，除非用户明确需要；每次改动后都重新看底部当前价。默认 2K 贴图已经够多数游戏资产。
5. 记录：模型档位、是否 T-pose、页面 **“生成模型 N”** 的当前价 N、完整 prompt。

### 3.4 提交与等待

1. 点页面可见的 **生成模型 N** 按钮（只点一次），记录开始时间和当前价 N。
2. 如果弹出登录框：不要重复点生成；回到 3.1 请用户登录，登录完成后重新确认 prompt 与选项还在，再点一次生成。
3. 生成期间最多每 15–20 秒看一次状态（`dsh_browser_screenshot` 或查询页面文字）。不要密集刷新页面。
4. 等这些信号同时出现：加载/排队/生成中的状态结束；右侧“资产”面板出现新模型；中间查看器显示新模型。若 8–10 分钟仍无结果，报告用户当前状态；不要重复计费提交。
5. 生成完成后先用 `dsh_browser_screenshot` 看结果是否满足 Asset Spec。若明显不对，按第 2 节的省积分规则处理。

### 3.5 导出/下载

1. 保持最新生成的模型在查看器中选中（必要时在右侧“资产”里点最新那一项）。
2. 用 `dsh_browser_screenshot` + `dsh_browser_snapshot` 找可见的 **下载 / 导出 / Export / Download** 按钮或资产的 `⋯` 菜单。
3. 格式优先 **GLB**（保留材质与贴图、导入 Blender 最稳）；如果 Tripo 只提供 FBX/OBJ 或用户明确要绑定格式，则选 FBX。不要选 STL（丢贴图）。贴图尺寸用默认/原始，不要额外选 4K/8K。
4. 点击下载/确认后等待几秒，然后到工作区用收集脚本找到文件（见第 4 节）。
5. 如果下载没有落到默认位置，或弹出文件夹选择，先截图/查看文件；找不到时可用 `dsh_browser_download` 下载页面上可见的直接导出链接（若有）。仍失败就把 Tripo 下载界面截图/状态告诉用户，不要卡住。

### 3.6 页面变化/失败时的恢复

- 登录框找不到/页面空了：`tripo3d_open_browser page:"generate"`；仍不行就 `dsh_browser_open` 目标 URL。
- 工作台文字模式 UI 改动：先截图看当前界面；可尝试左侧导航“模型”，再找输入框/笔图标。
- 备用入口：只用 `https://studio.tripo3d.com/` 系列页面，不要切回 `tripo3d.ai`（账号和积分体系不同）。打开 `https://studio.tripo3d.com/event` 后点顶部“3D 工作台”，或直接打开 `https://studio.tripo3d.com/workspace/generate`，再在左侧“模型”的四个输入图标里找笔图标。
- 登录/验证码页面由用户处理；绝不绕过。
- 不要用本地脚本伪造、替代 Tripo 生成的模型。

更细的界面元素与命令见 `references/tripo-studio-ui.md`。

## 4. 把下载模型转为 Blender 工程并交付

### 4.1 建立任务工作区

在当前会话工作区下建一个纯 ASCII 的短任务目录，例如：

`tripo3d/<asset-slug>-<yyyymmdd-hhmm>/`

里面最终应有：`source.<ext>`、`<asset-slug>.blend`、`<asset-slug>-preview.png`、`metadata.json`、`report.json`。文件名用 ASCII，场景/集合显示名可以用中文。目录已存在就加序号，不覆盖旧成果。

### 4.2 收集刚下载的文件

使用 `tripo3d_status` 返回的 `scriptDir` 里的 `collect_latest_model.py`：

```powershell
$python = Join-Path $env:USERPROFILE ".dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $python "<scriptDir>\collect_latest_model.py" --within-minutes 20 --destination "<jobDir>\downloads"
```

- 输出 JSON 的 `preferredModel` 就是导入用模型路径（ZIP 会被自动解压并挑选 `.glb` 优先的模型）。
- 已知下载路径时加 `--path "<file>"`。
- 没找到：先查 `%USERPROFILE%\Downloads`、桌面最近的 `.glb/.fbx/.zip`，或重新走 3.5 的下载。

### 4.3 写 metadata.json

```json
{
  "brief": "用户的中文/原文需求（可截断到 500 字）",
  "prompt": "实际提交给 Tripo 的英文 prompt",
  "model": "H3.0",
  "credits": 35,
  "taskUrl": "生成后浏览器地址栏的项目 URL（拿不到就填工作台 URL）",
  "tPose": true,
  "textureSize": "2K",
  "topology": "default",
  "generatedAt": "ISO 时间"
}
```

`credits` 填“生成模型 N”按钮上的当前价 N（常见：H3.0=35、H3.1=50、H3.5 预览版=65；带删除线的原价不算）。metadata 只是记录，不会触发额外请求。

### 4.4 运行 Blender 转换

```powershell
$blender = "<tripo3d_status 返回的 blenderPath>"
$script  = "<scriptDir>\tripo_to_blend.py"
& $blender --background --factory-startup --python $script -- `
  --input "<preferredModel>" `
  --output "<jobDir>\<asset-slug>.blend" `
  --name "<显示名称，可中文>" `
  --preview "<jobDir>\<asset-slug>-preview.png" `
  --metadata "<jobDir>\metadata.json" `
  --report "<jobDir>\report.json"
```

超时至少给 300000 ms。读取输出最后一行的 `TRIPO_BLEND_RESULT {...}`（或 `TRIPO_BLEND_ERROR`），检查：
- `ok: true` 且 `verified: true`；
- `stats.meshObjects >= 1`；
- `stats.images == stats.packedImages`；
- `warnings` 为空（或只有可以解释、不影响交付的项）。

脚本会：
- 导入 GLB/GLTF/FBX/OBJ/STL/USD；
- 把资产放进 `Tripo · <名称>` 集合，把相机和 3 盏 Sun 灯放进 `Studio` 集合；
- 打包所有外部贴图，使 `.blend` 可移动；
- 在场景属性与 `Tripo_Info` 文本块写入 prompt、模型、积分、来源和时间；
- 渲染 1024×1024 PNG 预览；
- 保存后重新打开 `.blend` 验证。

### 4.5 验收与交付

1. 用 `read_image` 看 `<asset-slug>-preview.png`。不能是黑图、空白、镜头切进模型、只看到一半。若镜头/渲染异常：
   - 先确认 `.blend` 的 `ok/verified` 仍为 true；
   - 可用 `--engine workbench` 重跑到同一 `.blend` 或新文件名，再检查预览。
2. 如果模型带有重要语义错误（例如用户要“短剑骑士”却生成成双手空空的骑士），在最终回复里如实说明，不要把它包装成完美结果；必要时先按省积分规则重试。
3. 调用 `present` 呈现：
   - `<jobDir>\<asset-slug>.blend`（主交付）
   - `<jobDir>\<asset-slug>-preview.png`（辅助查看）
4. 最终回复简洁报告：
   - Tripo 模式与模型档位（如 H3.0 / H3.1）；
   - 本次消耗积分 N（以及是否用了 T-pose / 2K / 其他选项）；
   - `.blend` 路径、预览图路径；
   - 关键统计：三角面数、材质/贴图数、尺寸（米）、是否含骨骼；
   - 如果贴图数打包完整、`.blend` 已重新打开验证，可一句话说明。
5. 把 `metadata.json`、`report.json` 留在同一任务目录，方便游戏建模师追溯 prompt 与积分。

## 5. 常见错误与处理

| 现象 | 原因 | 处理 |
|---|---|---|
| 点“生成”后弹出登录 | 未登录/登录过期 | 不重复点；请用户在内置浏览器登录，回来再确认、再点一次 |
| 生成按钮上的积分突然变大 | 模型档位或付费选项被改动 | 恢复 H3.x / 2K 默认、关掉不需要的开关，再核对 N |
| 只想要一个资产却出现底座/第二件物品 | prompt 不够“单主体” | 重写为单主体 + `single isolated asset`；必要时免费重试/经同意再生成 |
| 细线、羽毛、链条糊成一团 | AI 3D 对薄/细结构不稳定 | 先在 prompt 中概括成实心块面；交付后由建模师细化 |
| 角色不是 T/A-pose | 没开 T-pose 或 prompt 冲突 | 角色需要绑定时开 T-pose 并写 neutral pose；不要同时写 action pose |
| 下载找不到文件 | 浏览器保存位置/权限/弹窗 | `collect_latest_model.py` 扫 Downloads+桌面；看最近文件；必要时用页面直接下载链接 |
| 预览全黑/镜头不对 | 模型尺寸/原点异常或渲染失败 | 检查 report 的 bounds；用 `--engine workbench` 重跑；仍失败则交付 .blend 并说明 |
| 没有 `tripo3d_*` 工具 | Host 插件未加载/未刷新 | 让用户刷新 DSH 页面或重启 DSH；不要伪造 .blend |

## 6. 交付前自查清单

- [ ] `tripo3d_status` 显示 enabled 且 skillInstalled。
- [ ] 登录确认过；没有在未登录时点击生成。
- [ ] Prompt 是英文、单主体、结构清晰、关键词密度高。
- [ ] 记录并核对了“生成模型 N”当前价积分，没有未经说明的第二次生成或付费后处理。
- [ ] 通过 Tripo 自己生成并导出了模型文件；没有本地伪造模型。
- [ ] `.blend` 经 Blender 重新打开验证，贴图全部打包，`report.json` 为 `ok:true`。
- [ ] 预览图已实际查看，模型完整入镜。
- [ ] 已用 `present` 呈现 `.blend`（和预览图），最终回复包含积分与统计。

## 参考文件

- `references/prompt-playbook.md`：分类型 prompt 模板、差→好改写、成本选择与失败模式。
- `references/tripo-studio-ui.md`：已实测的页面路径、按钮/选择器、登录检查、DOM 快捷脚本与回退入口。
