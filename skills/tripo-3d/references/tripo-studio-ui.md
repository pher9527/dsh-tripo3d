# Tripo Studio（studio.tripo3d.com）界面与自动化参考

本文件记录 `tripo-3d` skill 在 **`https://studio.tripo3d.com`** 上实测的页面结构、按钮、价格与操作顺序（2026-12-18，已登录账号状态）。Tripo 随时会改版；如果页面与这里不同，以**截图 + 可访问性树**为准，不要盲点坐标。

> **域名边界**：本机 Tripo 使用 `https://studio.tripo3d.com`，不要使用 `studio.tripo3d.ai`。两者账号与积分不通用，切换域名会丢掉当前登录态和积分。

## 1. 入口

| 用途 | URL |
|---|---|
| 活动页（Host 打开开关时自动进入的页面） | `https://studio.tripo3d.com/event` |
| 3D 生成工作区（Agent 实际生成使用） | `https://studio.tripo3d.com/workspace/generate` |
| 工作台首页 | `https://studio.tripo3d.com/` |

- 活动页 `/event`：顶部有 `3D 工作台 / 首页 / 资产 / 活动`，当前活动为“奇迹星衣”（Tripo × Bilibili 直播）和往期“三体 · 全球3D战舰共创计划”。右上角有积分/账号区域、`发送至 3D 软件`、`升级 H3.5 大促`。
- 生成页 `/workspace/generate`：标题为“生成 3D 模型——图片 / 文本转 3D：快速、专业、免费 | Tripo Studio”。
- 未登录时右上角是 `注册/登录`；已登录时显示积分和头像，没有 `注册/登录`。

## 2. 登录状态与处理

**未登录**：
- 页面右上角有 `注册/登录` 按钮；或
- 页面已弹出 `[role=dialog]`，里面有 `欢迎使用 Tripo`、`微信登录`、`使用微信扫一扫，确认登录`，并显示二维码。

**登录框第一屏没有 input 元素**（它直接显示微信二维码 / 登录入口），所以**不要**用 `querySelector('input')` 判断是否存在登录框。用文字 + 可见尺寸：

```js
(() => {
  const loginText = /欢迎使用\s*Tripo|微信登录|使用邮箱继续|使用 Google|使用密码|Sign in|Log in|Sign up|Continue with email/i;
  const dialog = [...document.querySelectorAll('[role=dialog]')].find(d => {
    if (!loginText.test(d.innerText || '')) return false;
    const r = d.getBoundingClientRect();
    return r.width >= 200 && r.height >= 200 && getComputedStyle(d).display !== 'none';
  });
  const loginBtn = [...document.querySelectorAll('button')].some(b =>
    /^(注册\s*\/\s*登录|Sign in|Log in|Sign up)$/i.test((b.innerText || '').trim()) &&
    b.getBoundingClientRect().width > 0);
  return { needLogin: !!dialog || loginBtn, dialog: !!dialog, loginBtn, url: location.href };
})()
```

**已登录**：右上角显示积分和头像；打开生成页可以正常提交。

未登录的处理：
1. 用户没看到登录窗时，调用 `tripo3d_open_browser page:"login"`，在 Host 的内置浏览器窗口打开 `https://studio.tripo3d.com/event` 并自动点“注册/登录”，唤起微信登录框。
2. 请用户“请在弹出登录窗里用微信扫码登录，完成后回我‘已登录’”，然后等待；不要催，不要尝试用其他方式绕过。
3. **绝不**索要密码/验证码，不代填，不在此之前点生成按钮。
4. 用户确认后，在工具窗口用 `dsh_browser_open` 打开生成页并重新检查 `needLogin`；如仍显示未登录，先 `dsh_browser_refresh`，仍不行再请用户在工具窗口登录一次。

**窗口差异（实测）**：
- Host 的 `tripo3d_open_browser` 打开/唤起的是 **登录窗**（用户看到的那个 `dsh-browser [session-...]` 窗口）。
- Agent 的 `dsh_browser_*` 操作的是本任务的 **工具窗口**。它是另一个内置浏览器窗口，但共享登录 Cookie。
- 两者可能同时存在、各自页面不同。Host 登录窗默认停在 `/event`；工具窗由 Agent 导航到 `/workspace/generate`。已实测：在其中一个窗口登录后，另一个窗口访问 .com 也会处于登录态。

## 3. 生成页（`/workspace/generate`）

### 3.1 顶部与左侧导航

顶部：`TRIPO` logo、`3D 工作台`、`首页`、`资产`、`活动`；右侧 `发送至 3D 软件`、积分数字、`升级 H3.5 大促`、通知/帮助、`ICP`、头像/`注册/登录`。

左侧竖排导航（实测 .com）：
`图片`（2D 生成，**不要用**）· `模型`（3D 生成，当前页）· `智能拆分` · `补全部件` · `重拓扑` · `智能 UV` · `贴图生成` · `编辑` · `贴图放大` · `PBR` · `动画` · `App`。

> 不同版本可能显示 `智能拆分`/`部件补全` 等略有不同的中文标签，以当前左侧栏为准。

### 3.2 生成面板（左侧）

- 顶部两个模式标签：`高精度模型` 与 `智能网格`。默认是 `高精度模型`。**不要默认切到智能网格**。
- 输入模式行有 4 个无文字图标按钮：
  1. `add-image` 单张图片
  2. `multi-view` 多视图
  3. `images` 多图
  4. `pen` **文字生 3D** ← 用这个
- 选文字模式后出现 textarea：placeholder 为 `描述你想生成的模型...`，maxlength 1000，右下角有 `0/1000` 计数和 `T-姿势` 按钮。
- 图片模式显示上传区：`上传`，`JPG,PNG,WEBP 图片大小 ≤ 20MB`；另有 `上传 3D 模型`（OBJ、FBX、STL、GLB ≤150MB）。
- 下方设置：
  - `通用设置` / `几何与贴图`（旧版/.ai 称“几何与纹理”）：点击后展开纹理生成、纹理质量（`无接缝`、`2K`、`4K`、`8K`）、`去光处理`、`PBR`、`拓扑`、`面数控制` 等。改这些会改变积分，默认别动。
  - `订阅专享`：`分部件生成`（New）、`8K 贴图`（New）、`模型私密性`。**已登录 .com 账号默认显示 `仅分享`**（不是公开；实测）；不要擅自改成 `公开`。
- `AI 模型` 选择器（页面底部）与黄色主按钮：

| 选择器显示 | 实测价格（当前价） | 备注 |
|---|---|---|
| `H3.5 预览版`（New；忠于所见，细节如真） | 65（按钮同时显示删除线原价 135） | 页面首次打开默认是它，但会记住上次选择 |
| `H3.1 – 精细稳定` | 50 | 人物/精细资产优先档 |
| `H3.0 – 快速且均衡` | 35 | 普通资产默认优先档 |
| `H2.5 – 经典版本` | 35 | 与 H3.0 同价 |
| 智能网格 `P2.0` | 100（新账号可能有 `Trial x2`，当前价显示 0） | 有拓扑、生成数量 1/2/4、自定义面数等设置 |

- 主按钮文本是 `生成模型 N`（如 `生成模型 65 135` / `生成模型 50` / `生成模型 35` / `生成模型 100 0`）。**只认当前实际扣除的价**：带删除线的数字是原价，不算；试用场景下 100 被划掉、当前价是 0。
- 页面会记住上次选择的模型档位和设置，**每次生成前都核对当前档位与当前价**。

### 3.3 中央与右侧

- 未生成时中央显示 `准备好创造新的 3D 模型了吗？使用图片或文字 一键生成3D模型`（或 `使用图片或文字 一键生成3D模型`）。
- 生成中/完成后为 3D 查看器与新模型。
- 右侧标签：`资产` / `属性` / `历史记录`（.com 多了历史记录）；资产面板有“上传 3D 模型”和 `管理`。新模型会出现在资产列表顶部并被加载到查看器。
- 首次进入可能弹出“智能拓扑网格 P2.0”介绍浮层；它可能遮住登录框，按一次 Escape 或点它的关闭按钮即可关闭。

## 4. 文字生 3D 的完整操作

1. 在工具窗口 `dsh_browser_open` 到 `https://studio.tripo3d.com/workspace/generate`，确认已登录、在 `高精度模型` 模式。
2. 点笔图标切到文字模式：

```js
(() => {
  const icon = document.querySelector('.i-tripo\\:pen');
  const btn = icon && icon.closest('button');
  if (!btn) return 'pen icon not found';
  btn.click();
  return 'text mode clicked';
})()
```

   - 如果刚把 `智能网格` 切回 `高精度模型`，输入模式可能重置为单图，textarea 不在；此时再点一次笔图标。

3. 填 prompt：
   - 首选：`dsh_browser_click` 定位 `textarea[placeholder*="描述你想生成的模型"]`，`dsh_browser_type` 输入，`dsh_browser_get_value` 核对。
   - 备选（将 `YOUR_PROMPT_HERE` 换成 JSON 转义后的 prompt）：

```js
(() => {
  const ta = [...document.querySelectorAll('textarea')].find(t =>
    t.getBoundingClientRect().width > 0 && /描述你想生成的模型/.test(t.placeholder || ''));
  if (!ta) return 'textarea not found';
  const prompt = "YOUR_PROMPT_HERE";
  const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, prompt);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { length: ta.value.length, ok: ta.value === prompt };
})()
```

4. 选模型档位：
   - 普通资产/默认：`H3.0 – 快速且均衡`（35）。
   - 人物/角色/精细资产：`H3.1 – 精细稳定`（50）。
   - `H3.5 预览版`（65）只在用户明确要求最高精度或 H3.1 仍不够时考虑，不默认。
   - 用 `dsh_browser_click` 点开底部当前档位名，再点下拉目标项（选项是可见文本，如 `H3.1 – 精细稳定`）。如语义点击打不开下拉，用 `dsh_browser_screenshot` 找到底部模型栏坐标点开。选中后按钮文本应变成目标档位。
5. 需要 T-pose 的人形/动物：点 `T-姿势` 按钮一次（按钮高亮/状态改变），看底部当前价是否变化（实测未见额外加价）。
6. 读 `生成模型 N` 的当前价 N，并对照上表。若突然大于预期，检查档位、4K/8K、PBR、去光、分部件、生成数量是否被打开；必要时停下问用户。
7. 点 `生成模型 N`（只点一次），记录开始时间和 N。
8. 等待：每 15–20 秒截图/看页面文字，直到生成结束并出现新模型。不要反复刷新或连点。

## 5. 生成完成后的导出/下载

当前账号在检查时未执行生成，因此登录后的导出界面按钮未实测；按以下原则操作，到实际界面时以截图和可访问性树为准：

1. 确保选中的是最新生成的那个模型（右侧 `资产` 里最新/被高亮的卡片；必要时点它）。
2. 找可见的 `下载`、`导出`、`Export`、`Download` 或查看器上的下载图标 / `⋯` 菜单。
3. 格式优先：
   - `GLB`（含贴图与 PBR 材质，Blender 导入稳定）；
   - 需要骨骼/动画或用户指定时选 `FBX`；
   - 不选 STL（无贴图）；OBJ 仅在只有该选项或用户要求时使用。
4. 贴图大小保持默认/原始；不要额外点 4K/8K 或付费转换。
5. 确认后等几秒，运行 `collect_latest_model.py` 在 Downloads/桌面找最近的模型或 zip。找不到时检查最近修改的 `.glb/.fbx/.zip` 或页面直接导出链接。
6. 不要在导出按钮上连点，避免多份同名副本。

## 6. 失败与回退（只留在 .com）

- 登录框找不到/页面空了：`tripo3d_open_browser page:"login"`（登录窗）或 `dsh_browser_open` 重新打开生成页（工具窗）。
- 工作台文字模式 UI 改动：先截图看界面；尝试左侧导航 `模型`，再找笔图标或 placeholder `描述你想生成的模型...` 的 textarea。
- **不要切回 `tripo3d.ai`**：账号/积分体系不同；本机 skill 绑定 `.com`。如果 `.com` 页面异常，先刷新/重新打开 `/workspace/generate`，再查看 `.com/event` 是否有站点公告。
- 登录/微信扫码/验证码由用户本人处理；绝不绕过。
- 不要用本地脚本伪造或替代 Tripo 生成的模型。

## 7. DOM/交互提示

- Tripo 是 Vue 应用，弹层/下拉用 Reka UI；JS `element.click()` 能触发普通按钮，但不一定能打开下拉。需要时用 `dsh_browser_click`（真实鼠标事件）或截图坐标。
- textarea 用原生 setter + `input` 事件最稳；直接改 `.value` 不会同步框架状态。
- 下拉选项是可见文本（`H3.5 预览版`、`H3.1 – 精细稳定`、`H3.0 – 快速且均衡`、`H2.5 – 经典版本`），选中后底部按钮文本会变成该项。
- Cookie 横幅/“智能拓扑网格 P2.0”介绍浮层的关闭按钮或 Escape 可以清掉；如果挡住登录框，先关闭浮层。Host 的自动登录脚本会先发一次 Escape，再按 `欢迎使用 Tripo`/`微信登录` 文案确认登录框是否真的可见。
- 页面右上角“立即抢购 / 升级 H3.5 大促”是付费推广：不要点，不要购买或升级订阅。积分不足时停下告知用户。
- 左侧 `图片` 是 2D 图片生成，不是 3D 模型生成；文生 3D 从 `模型` → 笔图标进入。

## 8. 已实测记录（2026-12-18，studio.tripo3d.com）

- 未登录访问 `/event` 与 `/workspace/generate` 可见 `注册/登录`；点击后弹出 `欢迎使用 Tripo` / `微信登录` 的二维码弹窗，第一屏无 input。
- 登录后右上角显示积分和头像；生成页默认 `高精度模型`，模型选择器初始 `H3.5 预览版`（随上次选择记忆）。
- `.com` 实测当前价：H3.5 预览版 65（删除线原价 135）、H3.1 50、H3.0 35、H2.5 35；智能网格 P2.0 100，新账号有 `Trial x2` 时当前价 0。
- 左侧第 4 个笔图标（`.i-tripo\:pen`）切换后出现 placeholder `描述你想生成的模型...` 的 textarea；`T-姿势` 按钮可见。
- 登录后模型私密性默认显示 `仅分享`。
- 生成页首次打开可能弹出 `智能拓扑网格 P2.0` 介绍浮层；Escape 可关闭。
- Host 打开 `https://studio.tripo3d.com/event` 后，已登录账号会直接停在活动页（显示积分和头像）。未登录时 Host 的自动脚本会点 `注册/登录` 并检测登录框，检测文案已覆盖 `.com` 的 `欢迎使用 Tripo` / `微信登录`（.com 微信二维码弹窗本身已人工点击验证；Host 自动点击在该弹窗上的表现需在下次退出登录后复验）。
