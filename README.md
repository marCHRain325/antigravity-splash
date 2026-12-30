> [!IMPORTANT]
> **Credits & Attribution / 致谢与素材声明** — 本项目内置视觉立绘、贴纸与主题壁纸素材均仅用于**个人学习、开源交流与非商业用途**，详尽署名置顶如下（同步归档于 [CREDITS.md](./CREDITS.md)）。

## Credits & Attribution / 致谢与素材声明

本项目为面向 **Google Antigravity** 桌面端启动体验的开源增强工具，内置视觉立绘、贴纸与主题壁纸素材均仅用于**个人学习、开源交流与非商业用途**。

### 1. Gemini 贴纸套组（Stickers）

- **原作者 / Author**：B 站 UP 主 **`心花的鲸鲸`**
- **来源作品 / Post Title**：《自制Gemini吉米奈表情包/贴纸套组》
- **来源链接 / Source**：[`cv54068352`](https://www.bilibili.com/opus/1274284313942163465)
- **原作者声明**：
  > 「喜欢可自取，直接让Ai抓取就好。纯粹分享，请勿用于商业用途」
- **说明**：本项目 `assets/stickers/` 中的 12 张透明 PNG 贴纸均整理自上述公开分享，并保留原角色形象与非商业分享约束。

### 2. 社区 Gemini 娘角色原型参考（Character Reference）

- **角色原型起源**：社区创作者 **`zipzip`**
- **参考资料**：B 站 UP 主 **`Xx勿忘xX`**（[`cv53671353`](https://www.bilibili.com/read/cv53671353/)）等社区公开二创设定参考

### 3. 16:9 亮/暗双模式主视觉立绘与主页壁纸（Hero Illustrations & Theme Wallpapers）

- **覆盖文件**：
  - `assets/heroes/hero_light.png`、`assets/heroes/hero_dark.png`
  - `theme-plugin/antigravity-gemini-theme/assets/home-light.webp`、`theme-plugin/antigravity-gemini-theme/assets/home-dark.webp`
- **说明**：基于社区 Gemini 娘角色视觉特征，为本开源项目专属生成的 16:9 亮色（Starlight Dawn）与暗色（Cosmic Starlight Night）非商用原创画面。

### 4. 自定义素材替换与非商业声明（Custom Assets & Non-Commercial Notice）

- 开源用户可通过将自定义图片放入 `assets/custom/` 目录，随时替换为自己的立绘或贴纸素材。
- **Non-Commercial Notice**：All character illustrations, stickers, and wallpapers bundled in this repository are strictly for **personal study, open-source sharing, and non-commercial use only**. Do not sell, redistribute commercially, or use these assets for commercial promotion. If you are a rights holder and have any concerns, please open an issue so we can address or remove the relevant asset promptly.

---

<div align="center">

# Antigravity Splash · Gemini Starlight

**面向 Google Antigravity Windows 桌面端的开源全屏启动动画、零代码可视化设置器与同风格原生主题插件**

[![Windows](https://img.shields.io/badge/Platform-Windows%2010%2F11-4F46E5?style=flat-square)](#环境要求)
[![Python](https://img.shields.io/badge/Python-3.10%2B-6366F1?style=flat-square)](#环境要求)
[![License: MIT](https://img.shields.io/badge/Code%20License-MIT-7C8CFF?style=flat-square)](./LICENSE)
[![Theme](https://img.shields.io/badge/Theme-WCAG%20AA%20Verified-10B981?style=flat-square)](#4-一键安装-antigravity-原生主题插件)

<p>
  <img src="docs/screenshots/splash-dark.webp" alt="Antigravity Splash 星穹幻夜暗色模式" width="92%" />
</p>

</div>

> **非侵入式安全设计**：本项目绝不修改 `Antigravity.exe` 或官方安装目录内的任何文件。独立快捷方式通过 `pythonw.exe` 无黑框拉起 `launch.pyw` 并借用官方图标，同时自动读取并继承原有 `Antigravity.lnk` 的启动参数（如 **Powertools** 等插件所需的 `--remote-debugging-port=0`），Antigravity 更新后依然稳定可用。

---

## 效果预览

### 1. 星河柔光双模式（亮色 · 星河晨曦 / 暗色 · 星穹幻夜）

| 星河晨曦（Light） | 星穹幻夜（Dark） |
| :---: | :---: |
| ![星河晨曦亮色启动画面](docs/screenshots/splash-light.webp) | ![星穹幻夜暗色启动画面](docs/screenshots/splash-dark.webp) |

### 2. 多套场景动效 × 副标题入场动效（双引擎同步支持）

| 流星许愿（`meteor`）+ 打字机逐字（`typewriter`） | 樱瓣轻舞（`sakura`）+ 流光扫影（`shimmer`） |
| :---: | :---: |
| ![流星许愿与打字机副标题](docs/screenshots/preset-meteor-typewriter.webp) | ![樱瓣轻舞与流光扫影副标题](docs/screenshots/preset-sakura-shimmer.webp) |

### 3. 小白零代码桌面可视化设置器（`settings.pyw`）

无需编辑代码或 JSON，双击桌面快捷方式即可改副标题、点选动效卡片、调时长与音量、更换自定义立绘、实时预览草稿并一键原子保存：

| 文案编辑与场景动效 | 动效按钮、外观滑块与自定义立绘 |
| :---: | :---: |
| ![桌面可视化设置器上半部分](docs/screenshots/settings-gui.webp) | ![桌面可视化设置器下半部分](docs/screenshots/settings-gui-effects.webp) |

### 4. 开源网页版悬浮自定义抽屉（`web/splash.html`）

用浏览器直接打开 `web/splash.html` 即可免安装零依赖体验全部动效、实时输入副标题并一键导出 `config.json`（作为桌面启动器嵌入运行时会自动严格隐藏）：

<p align="center">
  <img src="docs/screenshots/web-customizer-drawer.webp" alt="开源网页版悬浮自定义抽屉" width="90%" />
</p>

---

## 核心特性

- **全屏星河柔光双模式（Light & Dark）**
  - **Light（星河晨曦）**：珍珠白紫与淡樱粉极光渐变、飘落花瓣与四角星芒粒子，通透轻盈。
  - **Dark（星穹幻夜）**：深邃星夜靛蓝与 Gemini 蓝紫极光、景深星尘与旋转细弧星轨，沉静璀璨。
- **双渲染引擎架构（A / B 共享配置与素材）**
  - **引擎 A（`native`）**：基于 PyQt5 `QPainter` 的原生 60fps 双缓冲全屏渲染，极速秒开、零白屏，且按需惰性加载，不拖慢冷启动。
  - **引擎 B（`web`）**：基于 PyQt5 `QtWebEngine` 加载纯离线 HTML5 / CSS3 / Canvas 2D 页面，支持任意浏览器零依赖预览与二次创作。
- **4 套场景动效 × 3 套副标题动效（双引擎同步支持）**
  - **场景动效**：`starlight`（星河花雨）、`meteor`（流星许愿）、`sakura`（樱瓣轻舞）、`minimal`（极简静谧）。
  - **副标题动效**：`fade_up`（轻柔上浮）、`typewriter`（打字机逐字 + 星光光标）、`shimmer`（流光扫影）。
- **零代码可视化自定义**：内置 PyQt5 桌面设置器（`settings.pyw`）与网页独立预览悬浮自定义抽屉，支持实时草稿预览、一键换图、导出与原子保存 `config.json`。
- **Gemini 编程贴纸彩蛋**：左下角磨砂胶囊随机轮换 12 张可爱的 Gemini 开发日常贴纸（“加班写码”“抓虫Debug”“有点子”“限额429”“双子”等）及趣味提示语。
- **空灵星铃和弦音效**：启动时非阻塞播放柔和的 `starlight-chime.wav`，支持静音与音量调节。
- **原生插件兼容**：毫秒级纯 Python 解析本地官方 `Antigravity.lnk`，自动继承 `--remote-debugging-port=0` 等启动参数，无缝兼容 **Agy Powertools** 等插件。
- **配套 Antigravity 原生主页主题插件**：内置 `antigravity-gemini-theme`，提供成对的亮/暗 `Gemini Starlight` 配色及专属 `1920×1080` WebP 主页壁纸，全部核心前景色、语义色与 18 个语法高亮 Token 均通过 **WCAG AA** 对比度校验。
- **智能窗口就绪检测与防叠窗**：使用 Win32 Named Mutex 防止误连击重复弹窗；异步拉起 `Antigravity.exe` 后自动监听主窗口呈现，任意时刻按 `Esc` 或点击鼠标左键即可立即跳过。

---

## 双渲染引擎对比

| 特性 | 引擎 A：`native`（默认推荐） | 引擎 B：`web` |
|---|---|---|
| 底层技术 | Python + PyQt5 `QPainter` 原生双缓冲 | PyQt5 `QtWebEngine` + HTML5 / CSS3 / Canvas 2D |
| 启动速度 | 极快（无浏览器内核开销，适合日常高频使用） | 稍慢（需初始化 WebEngine，隐藏加载防白屏） |
| 视觉表现 | 60fps 羽化立绘、花瓣/流星/星尘、流光进度条、HiDPI 锐利排版 | CSS `backdrop-filter` 玻璃拟态、SVG 星图降级、Canvas 粒子 |
| 离线/浏览器预览 | 需 Python + PyQt5 | 支持直接用 Chrome / Edge 打开 `web/splash.html` 预览 |
| 二次创作门槛 | 修改 Python 绘图逻辑 | 直接编辑 HTML / CSS / JS，前端友好 |
| 切换方式 | 设置器点选，或 `config.json` `"renderer": "native"` | 设置器点选，或 `config.json` `"renderer": "web"` |

---

## 快速开始

### 环境要求

- Windows 10 / 11
- Python 3.10+（需安装 `PyQt5`；若使用引擎 B，另需 `PyQtWebEngine`）

```powershell
git clone https://github.com/marCHRain325/antigravity-splash.git
cd antigravity-splash
pip install PyQt5 PyQtWebEngine Pillow
```

### 1. 直接预览启动动画

**命令行预览（不启动 Antigravity.exe）：**

```powershell
# 引擎 A（PyQt5 原生）亮色 / 暗色预览
python -m src.cli --engine native --theme light --preview
python -m src.cli --engine native --theme dark --preview

# 体验流星 + 打字机 / 樱瓣 + 流光预设
python -m src.cli --theme dark --animation meteor --subtitle-effect typewriter --preview
python -m src.cli --theme light --animation sakura --subtitle-effect shimmer --preview

# 引擎 B（QtWebEngine）预览
python -m src.cli --engine web --theme dark --preview
```

**浏览器零依赖预览（无需安装 Python）：**

直接双击或用浏览器打开：

- 亮色模式：`web/splash.html?theme=light&preview=1`
- 暗色模式：`web/splash.html?theme=dark&preview=1`
- 直接展开自定义抽屉：`web/splash.html?theme=dark&preview=1&customize=1`

### 2. 打开桌面可视化设置器（零代码推荐）

直接双击根目录的 `settings.pyw`，或命令行启动：

```powershell
pythonw settings.pyw
```

### 3. 一键安装桌面 / 开始菜单快捷方式

```powershell
# 同时创建启动器与可视化设置器的桌面快捷方式（推荐）
powershell -ExecutionPolicy Bypass -File scripts/install_shortcut.ps1 -IncludeSettings

# 使用 web 引擎并同步创建开始菜单快捷方式
powershell -ExecutionPolicy Bypass -File scripts/install_shortcut.ps1 -Engine web -StartMenu -IncludeSettings

# 仅预览快捷方式计划，不写入文件
powershell -ExecutionPolicy Bypass -File scripts/install_shortcut.ps1 -IncludeSettings -DryRun
```

安装完成后：
- 双击桌面 **Antigravity (Gemini Start)**：播放全屏启动动画并自动拉起 Antigravity；
- 双击桌面 **Antigravity Splash Settings**：随时打开图形化界面修改副标题、动效与立绘。

### 4. 一键安装 Antigravity 原生主题插件

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_theme.ps1
```

脚本会将插件幂等同步至 `%USERPROFILE%\.gemini\config\plugins\antigravity-gemini-theme\`（可用 `-TargetRoot` 指定目录）。安装完成后：

1. 打开 Antigravity 的 **Settings > Appearance**。
2. 在主题预设中选择 **`Gemini Starlight`**（亮/暗双模式成对自动适配，并附带专属星河主页壁纸）。

---

## 自定义指南

### 1. 修改 `config.json`

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `renderer` | `"native"` \| `"web"` | `"native"` | 默认渲染引擎 |
| `theme` | `"light"` \| `"dark"` \| `"auto"` \| `"random"` | `"auto"` | 主题模式；`auto` 按本机时间 `06:00–18:59` 为 `light`，其余为 `dark` |
| `animation_preset` | `"starlight"` \| `"meteor"` \| `"sakura"` \| `"minimal"` | `"starlight"` | 场景动效预设：`starlight`（星河花雨）、`meteor`（流星许愿）、`sakura`（樱瓣轻舞）、`minimal`（极简静谧） |
| `subtitle_effect` | `"fade_up"` \| `"typewriter"` \| `"shimmer"` | `"fade_up"` | 副标题入场动效：`fade_up`（轻柔上浮）、`typewriter`（打字机逐字）、`shimmer`（流光扫影） |
| `min_duration_ms` | int | `2800` | 最短展示时长（毫秒，下限 `300`） |
| `max_duration_ms` | int | `4200` | 兜底最长展示时长（毫秒，防止慢启动长期遮挡屏幕） |
| `fade_in_ms` | int | `350` | 窗口淡入时长（毫秒，`0–2000`） |
| `fade_out_ms` | int | `450` | 窗口淡出时长（毫秒，`0–2000`） |
| `sound_enabled` | bool | `true` | 是否播放启动星铃和弦 |
| `sound_volume` | float | `0.45` | 音频音量（`0.0–1.0`） |
| `sticker_enabled` | bool | `true` | 是否显示左下角 Gemini 贴纸胶囊 |
| `antigravity_exe` | string | `""` | 自定义 `Antigravity.exe` 路径；留空时自动依次探测官方快捷方式、默认安装目录与 `PATH` |
| `antigravity_args` | string[] | `[]` | 额外追加给 Antigravity 的启动参数（优先级高于快捷方式继承参数，低于命令行透传） |
| `inherit_shortcut_args` | bool | `true` | 自动从原有官方 `Antigravity.lnk` 继承启动参数（如 Powertools 依赖的 `--remote-debugging-port=0`） |
| `brand_title` | string | `"Antigravity"` | 左侧主标题文字 |
| `quotes` | object | 见 `config.json` | `light` / `dark` 各自对应的随机诗意副标题列表；纯 ASCII 文案自动启用紧凑英文字距，中文文案自动启用舒展字距 |
| `sticker_captions` | string[] | 见 `config.json` | 贴纸胶囊右侧随机轮换的文案列表 |

> 即使 `config.json` 缺失、字段不全或格式损坏，启动器也会自动回退到内置安全默认值。

### 2. 通过 `assets/custom/` 一键替换素材

除在桌面设置器里点击选图外，你也可以直接把素材放入 `assets/custom/` 目录自动生效：

| 想要替换的内容 | 放置路径 | 支持格式 / 优先级说明 |
|---|---|---|
| 亮/暗双模式主立绘 | `assets/custom/hero_light.png` / `assets/custom/hero_dark.png` | 支持 `.png`、`.webp`、`.jpg`、`.jpeg` |
| 通用主立绘（双模式共用） | `assets/custom/hero.png` | 若未提供分模式立绘则自动采用此图；横图自动全屏铺满，竖图自动右侧柔光羽化 |
| 左下角贴纸集合 | `assets/custom/stickers/*.png` | 支持 `.png`、`.webp`、`.jpg`；只要目录内存在图片即替代内置贴纸随机轮换，标签取文件名 |
| 品牌徽标 Logo | `assets/custom/logo.svg` | 矢量 SVG 格式 |
| 启动提示音 | `assets/custom/chime.wav` | WAV 音频格式 |

若立绘文件缺失，两个渲染引擎均会自动降级为优雅的星轨与四角星芒几何构图，绝不报错或黑屏。

---

## 常用 CLI 参数

```text
--engine {native,web}                          覆盖渲染引擎
--theme {light,dark,auto,random}               覆盖主题模式
--animation {starlight,meteor,sakura,minimal}  覆盖场景动效预设
--subtitle-effect {fade_up,typewriter,shimmer} 覆盖副标题入场动效
--subtitle <text>                              临时覆盖本次显示的副标题
--brand-title <text>                           临时覆盖本次显示的主标题
--preview                                      仅预览动画，不拉起 Antigravity.exe 且不占互斥锁
--no-sound                                     本次运行静音
--no-sticker                                   本次运行隐藏贴纸胶囊
--config <path>                                指定自定义 config.json 路径
--screenshot <path>                            抓取指定时间点的 PNG 截图后自动退出
--screenshot-at <ms>                           截图时机（默认 1400ms）
--pass-arg <ARG>                               转发参数给 Antigravity.exe（可重复指定）
```

---

## 开发与测试

```powershell
python -W error -m unittest discover -s tests -v
```

---

## 开源协议与素材声明

- 本项目源代码与脚本采用 [MIT License](./LICENSE) 开源。
- 内置角色立绘、Gemini 贴纸与主题壁纸素材仅用于**个人学习、开源交流与非商业用途**。完整原作者署名、来源链接与非商用声明请参阅 [CREDITS.md](./CREDITS.md)。
