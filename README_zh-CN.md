<h1 align="center"><img src="web/favicon.svg" width="30" height="30" alt=""> Realistic</h1>

<p align="center">构建一个世界，<em>走进其中。</em></p>

<p align="center">
  <a href="https://www.npmjs.com/package/realistic"><img alt="npm 版本" src="https://img.shields.io/npm/v/realistic?style=flat-square&amp;color=7057dc"></a>
  <a href="https://www.npmjs.com/package/realistic"><img alt="npm 月下载量" src="https://img.shields.io/npm/dm/realistic?style=flat-square&amp;color=4078ff"></a>
  <a href="https://github.com/Haoming9527/realistic/stargazers"><img alt="GitHub 星标数" src="https://img.shields.io/github/stars/Haoming9527/realistic.svg?style=flat-square&amp;label=stars&amp;color=de9100"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="#工作原理">工作原理</a> ·
  <a href="#效果对比">效果对比</a> ·
  <a href="#示例提示词">示例提示词</a> ·
  <a href="skills/realistic/SKILL.md">使用指南</a>
</p>

**Realistic** 是为编程智能体设计的照片级写实 3D 创作技能。它能在 Blender、Three.js、Godot 4 和 Unreal Engine 5 中搭建和修复可编辑的场景，调整灯光、材质与镜头，并通过独立盲评找出画面中不自然的细节。

## 快速开始

使用 Node.js 22.20 或更高版本，在项目根目录运行以下命令。

```sh
npx realistic install
```

在 Skills CLI 中选择你使用的编程工具，然后开启新会话。在 Codex 中输入 `$realistic`，在 Claude Code 中输入 `/realistic`，或在 Cursor 中选择该技能。接着输入下方任意一条[示例提示词](#示例提示词)。

安装命令只会安装技能。请按项目需要另行安装渲染引擎和[相关依赖](#环境要求)。

<details>
<summary><strong>其他安装方式</strong></summary>

[npm 快捷命令](tools/npm/)会将参数传递给 Skills CLI。要直接指定工具，可运行 `npx realistic install -a codex`，也可将 `codex` 替换为 `claude-code` 或 `cursor`。

也可以在[安装页面](https://haoming9527.github.io/realistic/#install)选择安装方式。

- **让智能体安装**。请智能体将 [Realistic](https://github.com/Haoming9527/realistic/tree/main/skills/realistic) 安装到当前项目的技能目录，并确认能找到随附脚本。
- **直接复制**。使用 Node.js 18 或更高版本，在项目中运行 `npx github:Haoming9527/realistic install`。安装程序会将技能复制到 `.agents/skills/realistic`，保留已有安装。
- **Codex**。输入 `$skill-installer install https://github.com/Haoming9527/realistic/tree/main/skills/realistic`。重启 Codex 后，用 `$realistic` 开始提问。
- **Claude Code 插件**。依次运行 `/plugin marketplace add Haoming9527/realistic` 和 `/plugin install realistic@realistic`。必要时执行 `/reload-plugins`，再在新会话中调用 `/realistic`。

各安装方式使用同一份[技能目录](skills/realistic/)。[集成测试](tests/integration/)会核对三种工具安装后的文件，并检查 Codex 和 Claude Code 能否自动发现技能。

</details>

## 工作原理

Realistic 将你的描述转化为可编辑的 3D 场景。智能体可以根据渲染器、输出形式和画面中的问题[选择检查方法](skills/realistic/references/tools.md#choose-one-check)。每条建议都会说明先用哪个工具，以及如何观察结果。

[探索 3D 山景](https://haoming9527.github.io/realistic/#mountains) · [下载地形网格](web/media/mountain.glb) · [重建场景](showcase/mountains/) · ©swisstopo

把窗户的倒影画在陶壶贴图上，静帧里的倒影也能像照片一样真实。可一旦从壶边走过，就会发现倒影和釉面上的斑点粘在了一起。真实的倒影应该随视角移动，斑点则留在原处。

1. **搭建可编辑的场景**。智能体根据参考资料确定尺度、构图、光照和[基于物理的材质](skills/realistic/references/scene/look.md#choose-the-visible-surface)。遇到难以实现的效果时，它可以[调研最新技术](skills/realistic/references/scene/reference.md#research-a-rendering-method)，测试哪些方法适合你的渲染器和预算。
2. **验证画面变化**。智能体从可重复的机位[检查场景](skills/realistic/references/workflow/interactive.md)。以陶壶为例，它会移动相机，检查倒影是否相对釉面纹理移动。
3. **独立盲评**。每轮由一名新的[独立评审智能体](#如何检查画面)查看渲染图，不提供原始提示词或制作记录。制作智能体修复最明显的问题，再用相同机位复查，直到画面通过盲评或得到你的认可。

## 效果对比

每组对比都使用相同的单行提示词和 GPT-6.3 Astra Low，只有右图启用了 Realistic。

<table>
  <thead>
    <tr>
      <th width="50%" align="center">未使用 Realistic</th>
      <th width="50%" align="center">使用 Realistic</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#departure"><img src="web/media/without.png" width="640" alt="日出时分，蒸汽机车停在绿色车厢旁"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#departure"><img src="web/media/gallery/station-with.webp" width="640" alt="朝阳下，蒸汽机车与红色车厢之间的站台上有两只旧皮箱，黄铜时钟悬在上方"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#departure"><strong>清晨 6:18 发车 ↗</strong></a></td>
      <td align="center">Blender</td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#harbor"><img src="web/media/gallery/pier-v2/without.webp" width="640" alt="系缆桩后方的青绿色小船"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#harbor"><img src="web/media/gallery/pier-v2/with.webp" width="640" alt="潮湿的码头上，锈蚀的铁系缆桩和盘绕的编织缆绳正对一艘蓝色渔船"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#harbor"><strong>港湾 ↗</strong></a></td>
      <td align="center">Three.js</td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#night-shift"><img src="web/media/gallery/night-shift/without.webp" width="640" alt="检修平台旁的波音 747-400"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#night-shift"><img src="web/media/gallery/night-shift/with.webp" width="640" alt="机库里，琥珀色工作灯照亮波音747打开的发动机，检修舷梯和路锥映在地面上"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#night-shift"><strong>夜班 ↗</strong></a></td>
      <td align="center">Unreal Engine 5</td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#iss"><img src="web/media/gallery/iss/without.webp" width="640" alt="地球的蓝色地平线上方，国际空间站的太阳能电池板泛着金光"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#iss"><img src="web/media/gallery/iss/with.webp" width="640" alt="日光照亮国际空间站两侧成对的太阳能电池板，下方是蓝色的地球弧线"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#iss"><strong>日出时的国际空间站 ↗</strong></a></td>
      <td align="center">Godot 4</td>
    </tr>
  </tbody>
</table>

[拖动滑块对比原图 ↗](https://haoming9527.github.io/realistic/#departure) · [对比方法](benchmarks/#how-to-compare) · [下载运行日志](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

## 示例提示词

**静帧 · Blender**

> 用 Blender 拍一张日出时分的照片。场景是一座建于 20 世纪 30 年代的大型火车站。玻璃顶棚下，蒸汽从机车上方缓缓飘过。黄铜时钟指向清晨 6 点 18 分，两列火车之间的站台上还积着水，放着两只磨旧的行李箱。

**短片 · Blender**

> 用 Blender 做一个 6 秒的移动镜头。清晨的阳光照进自行车修理铺，镜头从工具架旁滑过。车轮正在转动，辐条的影子扫过地板。

**交互漫游 · Three.js**

> 用 Three.js 搭建一间可以自由走动的陶艺工作室。当我从上釉的陶壶旁走过时，窗户的倒影要沿着壶身滑动，釉面上的斑点要留在原位。

**修复已有场景**

> 椅子看起来悬在半空。请检查椅脚与地面的接触位置和阴影，让椅子看起来稳稳地落在地上。保持相机位置和墙上的光斑不变。

## 如何检查画面

以自行车修理铺为例，镜头起点和终点都能看到辐条的影子，移动到一半时却可能被工具架挡住。Realistic 会引导智能体在渲染整段影片前[检查沿途的视线遮挡](skills/realistic/references/blender/staging.md#test-a-moving-camera)。

1. **确定构图**。根据参考图设定场景尺度、机位和光照，选一个能验证效果的细节，例如地板上的辐条投影。
2. **采集画面**。每轮检查一张完整静帧。短片选取两到三个固定时间点，交互场景则在移动过程中[截取实际视图](skills/realistic/references/three/browser-check.md)。
3. **独立盲评**。每轮由一名新的独立评审者查看图片和一个[中立的问题](skills/realistic/references/review/review-log.md#get-the-neutral-question)。评审者先描述画面中的证据，再给出判断。发现不合理的细节时，指出具体位置，说明如何修复和验证。
4. **复查修改**。用相同的视角和时间点复查，直到画面通过评审或[由你确认](skills/realistic/references/review/blind-review.md#ask-for-human-review)。短片通过后再一次性渲染完整序列，检查运动、声音和编码。

**假设画面中的一切都存在，相机在现场拍出来会是这样吗？** 评审先看整幅画面，再分别检查主体上最容易露馅的细节和另一处能独立检验真实感的区域。每个疑点都要靠那个位置看得见的证据来解释。即使物理关系说得通，只要还有一处看起来像游戏画面或渲染图，整张就不通过。证据不足时保留判断。置信度不决定结果。

可选的[盲评工具](skills/realistic/references/review/review-log.md)使用 Python 核对匿名图片和评审报告。任何视角缺少证据，或结论与观察结果相矛盾，都无法通过。短片和交互场景还需要检查不同画面之间的连续性。

## 渲染器指南

| 渲染器 | 主要功能 |
| --- | --- |
| [Blender](skills/realistic/references/blender/blender-kit.md) | 搭建 Cycles 场景、设计运镜、设置材质、[导出间接光照](skills/realistic/references/blender/bake-indirect.md) |
| [Three.js](skills/realistic/references/three/hybrid.md) | 为静态场景设置多次反弹光照、局部探针和反射，在浏览器中截图 |
| [Godot 4](skills/realistic/references/godot/guide.md) | 用 GDScript 设置相机和灯光、调整表面效果、按固定视角重复截图 |
| [Unreal Engine 5](skills/realistic/references/unreal/guide.md) | 用编辑器 Python 脚本布置机位、检查可见性和材质，使用引擎原生功能截图 |

[地理数据导入](skills/realistic/references/scene/geography.md)和[自适应相机](skills/realistic/references/camera/adaptation.md)支持 Blender 和 Three.js。[图像检查工具](skills/realistic/references/scene/validation.md)可以处理任意渲染器输出的画面。

## 环境要求

按需准备以下工具。

- **编程智能体**需支持技能。独立盲评还要求它能启动可接收图片的独立子智能体。不同评审者的判断可能有差异。
- **Blender 示例**需要 Blender 4 或更高版本，支持 Cycles 和 AgX。
- **Three.js 辅助脚本**使用项目中已安装的 Three.js。浏览器检查需要 Chromium、Playwright 和 Pillow。离线 JavaScript 测试使用 Node.js 18 或更高版本及仓库锁定版本的 Three.js。
- **独立脚本**需要 Python 3.9 或更高版本。图像和媒体检查会用到 FFmpeg 和 ffprobe。

[配置指南](skills/realistic/SKILL.md#keep-each-project-together)涵盖 POSIX Shell 和 PowerShell。[跨平台测试](https://github.com/Haoming9527/realistic/actions/workflows/portability.yml)在 Windows、macOS 和 Linux 上检查安装包与独立脚本。

## 工具与本地示例

[共享数据规范](skills/realistic/references/scene/schemas.md)涵盖四个引擎的相机轨迹、日光方向与 PBR 材质、物体边界和几何检查。Blender 和 Three.js 可以播放运镜，Godot 和 Unreal 可以读取指定帧的机位。

<details>
<summary><strong>TypeScript 与数据验证</strong></summary>

JavaScript 项目可直接使用 [Three.js 辅助模块](skills/realistic/references/three/three-kit.md#typescript)。TypeScript 项目将配套的 `.d.mts` 文件复制到对应的 `.mjs` 模块旁即可。两者都使用项目中已有的 Three.js，使用技能无需编译。

如需修改模块，请在仓库中编辑 [TypeScript 源码](src/)，用 Node.js 18 或更高版本依次运行 `npm ci --ignore-scripts`、`npm run build` 和 `npm test`。

在仓库根目录运行 `npm run validate -- camera-track shot.json` 即可检查相机轨迹。其余规范名称为 `scene-look`、`scene-bounds` 和 `geometry-checks`。[Python 工具](skills/realistic/references/scene/schemas.md)还会验证物体间的关系等需要场景数据才能判断的条件。

</details>
<details>
<summary><strong>灯光、材质与相机工具</strong></summary>

| 任务 | 参考文档 |
| --- | --- |
| 为 Blender 场景布光 | [阳光、天空光和窗光](skills/realistic/references/blender/blender-kit.md)、[定向灯具、IES 配光文件与 HDRI 照明](skills/realistic/references/blender/luminaires.md) |
| 使用已有 PBR 贴图 | 在 [Blender](skills/realistic/references/blender/pbr-maps.md) 或 [Three.js](skills/realistic/references/three/pbr-maps.md) 中连接颜色、粗糙度、金属度和凹凸贴图 |
| 搭建 Three.js 场景 | [灯光、接触阴影与风化效果](skills/realistic/references/three/three-kit.md)、[积水反射](skills/realistic/references/three/puddles.md)、[两个平面间的一次漫反射](skills/realistic/references/three/bounce.md)、[行走控制](skills/realistic/references/three/walk.md)、[构图检查](skills/realistic/references/three/framing.md) |
| 在 Blender 和 Three.js 中复现运镜 | 共用[相机轨迹](skills/realistic/references/camera/director.md)，用 `--max-accel-px` [检查画面中的运动速度是否突变](skills/realistic/references/camera/motion.md#find-a-jolt-between-keys) |
| 检查修改效果 | [在浏览器中截图](skills/realistic/references/three/browser-check.md)，再[匿名对比画面](skills/realistic/references/review/regression.md) |

可以在固定机位下[复现四项视觉测试](tests/visual/)，观察灯光和表面材质的变化。这些测试与上方的效果对比使用不同的场景。

</details>

### 创建场景目录

智能体会沿用已有项目的目录结构。新建场景时，在克隆后的仓库根目录运行 `python3 skills/realistic/scripts/project.py my-scene`。[初始化脚本](skills/realistic/scripts/project.py)只补齐缺少的目录，保留已有内容。

```text
my-scene/
  source/         可编辑的场景和代码
  assets/         素材和署名信息
  previews/       预览图
  reviews/        内部评审材料和记录
  deliverables/   打包场景、成片或网站构建产物
```

### 搭建 Blender 窗光场景

[窗光示例](skills/realistic/references/blender/starter.md)中，一枝植物在石灰粉刷的墙面上投下影子，同一束阳光照亮了陶瓷花瓶上的沟纹釉面。想换成自己的模型，可以在第一条命令末尾加上 `--empty`，生成不带主体的布光场景。

在仓库根目录运行以下命令，生成可编辑的场景并检查光照，无需渲染成图。如果通过安装程序获取了技能，请将 `skills/realistic` 替换为实际安装目录。

```sh
blender -b --factory-startup --python-exit-code 1 -P skills/realistic/scripts/starter.py -- --output window.blend
blender -b window.blend --disable-autoexec --python-exit-code 2 -P skills/realistic/scripts/blocking.py -- --subject '^Vase' --light 'Afternoon sun'
```

打开 `window.blend` 查看场景，也可以先生成一张 [594 × 396 的构图预览图](skills/realistic/references/blender/starter.md#optional-framing-preview)，确认机位后再渲染成图。

### 运行检查

在仓库根目录[检查 Blender 环境](skills/realistic/references/blender/preflight.md)中的 Python 包、降噪支持和着色器输入，再运行示例测试。

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P skills/realistic/scripts/preflight.py -- --sockets
python3 -m unittest discover -s tests -p test_skill.py -v
```

示例测试会检查镜头移动途中立柱是否挡住阴影，以及材质示例能否生成可编辑的节点和遮罩。成片的视觉效果仍需独立评审。

先在仓库根目录运行一次 `npm ci --ignore-scripts` 安装测试依赖，再运行 `python3 -m unittest discover -s tests` 执行完整的离线测试。若未安装 Blender 或 FFmpeg，请查看测试摘要中跳过的项目。

## 部署演示网站

将 [`web/`](web/) 作为静态目录发布到站点根路径或子路径即可，无需构建。要在本地预览，请在仓库根目录运行 `python3 -m http.server 8000 --directory web`，然后打开 [localhost:8000](http://localhost:8000/)。

本仓库通过 GitHub Pages 自动部署该目录。更换域名时，请同步更新 `web/index.html` 中的社交分享预览图地址（`og:image`）。

## 星标趋势

<a href="https://www.star-history.com/#Haoming9527/realistic&amp;Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Haoming9527/realistic&amp;type=Date&amp;theme=dark">
    <img alt="Realistic 的 GitHub 星标数量变化" src="https://api.star-history.com/svg?repos=Haoming9527/realistic&amp;type=Date" width="100%">
  </picture>
</a>

---

[技能说明](skills/realistic/SKILL.md) · [静帧](skills/realistic/references/workflow/photograph.md) · [短片](skills/realistic/references/workflow/film.md) · [盲评](skills/realistic/references/review/blind-review.md) · [工具索引](skills/realistic/references/tools.md) · [MIT 许可证](LICENSE) · [许可与署名](NOTICES.md)
