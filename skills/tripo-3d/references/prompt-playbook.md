# Tripo 3D Prompt Playbook

这是 `tripo-3d` skill 的提示词手册。所有 prompt 都写成 **英文**，目标长度 45–75 词（硬上限 120 词以内）。

## 1. 公式与信息顺序

`[Style / quality] + [Single subject] + [Proportion & silhouette] + [3–5 landmark features] + [Materials & palette] + [Short asset constraints]`

信息顺序很重要：
1. **先定风格**：`Stylized hand-painted game asset`, `Semi-realistic AAA game asset`, `Clean hard-surface sci-fi asset`, `Low-poly stylized game asset`.
2. **只写一个主体**：`a single ...`
3. **写大形**：头身比、胖瘦、长短、宽窄、轮廓。
4. **写识别点**：最多 3–5 个，带位置和数量。
5. **写材质与主色**：三种以内颜色最稳。
6. **收尾约束**：单主体、居中、完整、无底座/文字/场景。

不要在 prompt 里写：故事背景、世界观、灯光参数、相机型号、渲染器、厂商名、版权角色名、复杂否定句。

## 2. 万能骨架

```text
[Style] game asset, a single [subject], [proportion/silhouette], [key feature 1], [key feature 2], [key feature 3], [materials and main colors], clean readable shapes, centered and isolated, [pose], no base, no environment, no text or logo.
```

## 3. 分类型模板

### 3.1 Q 版 / 风格化角色

```text
Stylized hand-painted game asset, a single chibi [archetype], [2.5] heads tall, oversized [headgear/hair], [signature outfit layer], [weapon/tool held in left/right hand], symmetrical silhouette, large readable shapes, [armor/cloth colors and materials], full figure centered and isolated, neutral A-pose, no base, no environment, no text or logo.
```

例：
```text
Stylized hand-painted game asset, a single chibi forest ranger, 2.5 heads tall, oversized hooded cloak and small antler headband, short bow held in the left hand, symmetrical silhouette, large readable shapes, moss-green cloth, warm brown leather, pale birch wood, full figure centered and isolated, neutral A-pose, no base, no environment, no text or logo.
```

### 3.2 写实/半写实人形角色

```text
Semi-realistic game character, one adult [role], [athletic/lean/stocky] build, [hair/helmet], [layered outfit with 2–3 pieces], [distinctive equipment], symmetrical silhouette, [main materials and two-tone palette], neutral standing A-pose, full body centered and isolated, no base, no environment, no text or logo.
```

要点：写清年龄感、体型、装备数量；不要写复杂微表情、飘动布料或复杂动作。需要绑骨时开 T-pose，并保持 `neutral A-pose` 与 `symmetrical`（T-姿势 开关打开后，Tripo 会按 T-pose 生成）。

### 3.3 生物 / 宠物

```text
Stylized game creature, a single [small/medium/large] [species], [round/lean] body, [one or two signature features], [tail/ears/wings count and placement], soft sculpted forms, [materials and colors], full body centered, neutral standing pose, single isolated asset, no ground, no extra creatures, no text.
```

### 3.4 武器

```text
[Style] game weapon, one [type of weapon], [length and width], [blade/head shape], [guard/hilt/pommel or stock/barrel details], [one accent feature with a position], clean silhouette, [metal + secondary material], single isolated object, neutral product pose, no hands, no character, no base, no environment, no text or logo.
```

例：
```text
Semi-realistic sci-fi game weapon, one compact plasma pistol, short thick barrel and chunky grip, angular armored casing with two small vents on the top, glowing cyan energy cell on the left side, clean readable silhouette, weathered dark gunmetal and safety-yellow accents, single isolated object, neutral product pose, no hands, no base, no text.
```

### 3.5 道具

```text
Stylized game prop, one [object], [overall proportions], [main structural parts], [2–3 distinctive details], clean front silhouette, [materials and colors], single isolated object, centered, no extra props, no ground plane, no text.
```

### 3.6 载具

```text
[Style] game vehicle, one [vehicle type], [silhouette: low/wide/compact], [wheel/track/thruster count and position], [cockpit/window/cargo details], [2 strong color blocks], clean readable silhouette, single isolated object, neutral three-quarter presentation, no driver, no environment, no text.
```

### 3.7 场景物件 / 建筑

```text
Stylized game environment asset, one [small building/prop], [footprint and height], [roof shape and one side feature], [door/window/sign shape without readable text], [materials and palette], clean silhouette, single isolated object, no surrounding terrain, no characters, no text.
```

### 3.8 机械 / 硬表面

```text
[Style] sci-fi game asset, one [machine/robot part], [overall mass], [2–3 big armor blocks], [joint/sensor/vent placement], [main metal + accent color], sharp clean panel shapes, single isolated object, neutral pose, no base, no hands, no environment, no text.
```

## 4. 把用户的中文需求变成 prompt

步骤：
1. 圈出**主体**：把“骑士拿着剑”压成一个主体（骑士）。
2. 圈出**轮廓**：Q 版/写实、高矮胖瘦、大头/长身、宽/窄。
3. 挑 **3–5 个**最具辨识度的特征：武器、头饰、披风、护甲、背包、机械臂、单眼等。
4. 给**材质 + 2–3 个主色**，不要七彩色。
5. 写风格 + 资产约束收尾。
6. 通读一遍：有没有两个以上的“东西”？有没有大段抽象形容词？有没有互相冲突的姿势？

示例：
- 用户：“做一把赛博朋克风格的日式长刀，刀柄有红色缠绳，适合游戏。”
  → `Semi-realistic sci-fi game weapon, one long cyberpunk katana, slender slightly curved single-edge blade, long two-hand grip wrapped in matte red cord, small angular guard with a thin glowing cyan line, clean readable silhouette, weathered dark steel with brushed gunmetal fittings, single isolated object, neutral product pose, no hands, no character, no base, no environment, no text.`
- 用户：“一只圆滚滚的橘猫法师，戴尖帽，拿法杖，Q 版。”
  → `Stylized hand-painted game asset, a single round chibi orange tabby cat mage, very large pointed wizard hat, short wooden staff held in the right paw, small cape, symmetrical silhouette, soft sculpted shapes, warm orange fur, deep violet hat and cape, pale wood, full figure centered and isolated, neutral standing pose, no base, no environment, no text or logo.`
- 用户：“科幻补给箱，军绿色，有黄色标识。”
  → `Clean hard-surface sci-fi game prop, one compact military supply crate, wide rectangular body with reinforced corners and two front latches, large yellow hazard stripe panel (no readable lettering), weathered olive-green metal, dark gunmetal trim, single isolated object, centered, no extra crates, no ground plane, no text.`

## 5. 否定句 → 正面描述

| 不要写 | 改写 |
|---|---|
| no complicated details | clean, large readable shapes |
| no hair covering face | short hair, open face |
| don't make it too dark | mid-tone colors, clearly readable materials |
| no sci-fi elements | traditional fantasy design |
| not a weapon | empty hands |
| no extra limbs | two arms, two legs |
| not transparent | solid opaque material |
| no base | single isolated object, centered, no base（短尾约束保留） |
| no logo / no text | plain surface, no text or logo |

## 6. 档位选择与成本策略（2026-12-18 在 studio.tripo3d.com 实测）

**用户长期偏好：模型档位自主选择、优先保证质量；尽量用 H3.0，人物等需要精细的用 H3.1。**

| 选项 | 当前积分 | 说明 |
|---|---|---|
| 高精度模型 · H3.0 | 35 | **默认优先**；大多数道具、武器、载具、场景物件、背景资产。质量/积分平衡最好 |
| 高精度模型 · H3.1 | 50 | **人物/角色、近景、复杂硬表面等需要更精细时优先**；或 H3.0 明显不够细时升级用它 |
| 高精度模型 · H3.5 预览版 | 65（原价 135 划掉） | 只在用户明确要求最高精度、或 H3.1 仍达不到质量且确有必要时再考虑，不默认 |
| 高精度模型 · H2.5 | 35 | 与 H3.0 同价；除特定风格需要，优先 H3.0 |
| 智能网格 · P2.0 | 100（试用账号可能显示 `Trial x2` 且当前价 0） | 仅当用户明确要求干净四边面/低模面数控制/游戏直接可用网格时；数量/拓扑可能加价 |
| 通用设置里的 4K/8K 贴图、PBR、去光、分部件等 | 可能加价 | 用户没提就不开；每次改完看“生成模型 N”当前价 |
| T-姿势 | 未见加价 | 可能绑定的角色开启；改完仍要核对当前价 |
| 左侧“图片”（2D 生成） | 额外费用 | 文生 3D 不走这里；除非用户明确要概念图 |

场景决策：
- **普通道具/武器/载具/场景物/背景**：默认 **H3.0（35）**。
- **人物/角色/近景/复杂精细资产**：**H3.1（50）**。
- **H3.0 结果细节明显不足**（而任务确实需要更精细）：直接升 H3.1，不要为省 15 积分交付低质量结果。
- **H3.5 预览版（65）**：用户明确要求最高精度或 H3.1 仍达不到要求且确有必要时才用；不要每单默认开。
- **H2.5（35）**：和 H3.0 同价，通常没有理由优先于 H3.0。
- **严格低模 + 干净拓扑**：用户明确要求时才考虑智能网格 P2.0（100；注意试用提示和当前价）；否则先高精度生成再交付原始网格，让建模师本地处理。
- **一次失败后**：结构错 → 改 prompt，最多一次付费重试；表面小瑕疵 → 用后续编辑或本地整理，不重生成。
- **每次生成前核对**：当前档位是否为你这次选择的档位（页面会记住上次选择）；按钮当前价是否与上表相符（带删除线的原价不算）。

## 7. 失败模式与 prompt 修正

| 生成问题 | prompt 修正 |
|---|---|
| 多出一个底座/地台 | `isolated full figure, floating slightly above ground, no base`；不要写 `standing on a pedestal` |
| 出现第二件物品 | 删除 “with ... and ...” 中不必要的一项；只保留一个主体 |
| 细长部件断裂/糊掉 | 把线缆/丝带/羽毛概括为 `short thick` / `solid sculpted`；减少镂空 |
| 角色动作扭曲 | 删除动态动词；改为 `neutral A-pose, symmetrical, arms relaxed`；开 T-pose |
| 颜色杂乱 | 指定 2–3 个主色，删掉额外颜色；指定材质 |
| 风格偏写实/偏卡通 | style 词更强：`stylized hand-painted game asset` 或 `semi-realistic PBR` |
| 手部/道具融合 | 把道具写成 held in left/right hand，或先做“空手角色”，道具分开生成（额外成本，需用户同意） |
| 看不到某些特征 | 把特征移到前侧/顶部等显著位置；减少被遮挡的描写 |
| 脸部不对称/崩坏 | 先出 `helmeted` / `masked` 版本，或选择更明显的 `symmetrical` 特征；脸部细节少写 |
| 太暗/材质看不清 | 写 `mid-tone`, `readable surface details`, 避免 “black/dark” 作为唯一颜色 |

## 8. 图片生 3D（有参考图时）

- 用户提供参考图时，图片生 3D 比“先 2D 生成再 3D”更忠实也更省积分。
- 单张图片用单图模式；有 2–4 张一致视角时再用多视图；不要为了“更好”自己生成额外视角。
- 参考图应当：背景干净、主体完整、光照均匀、只有一件物品。
- 提示词可以只写风格和需要强调的材质/颜色，不要与参考图矛盾。
- 本地图片上传若无法由浏览器自动化直接完成，请让用户把图片拖入 Tripo 的参考图上传区一次，然后你继续选模型、检查积分、生成和导出。

## 9. Prompt 质检 9 条

1. 英文，≤75 词。
2. 只有一个 `a single ...` 主体。
3. 有比例或轮廓词（chibi、stocky、wide、large、compact 等）。
4. 有 3–5 个可命名的特征。
5. 有 1–3 个主要材质/颜色。
6. 有风格词。
7. 有资产约束收尾（isolated/centered/no base/no text）。
8. 没有互相冲突的姿势或风格。
9. 没有无法在 3D 中稳定生成的细薄、透明、复杂可动或文字元素。
