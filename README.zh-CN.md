# a11y-audit -- 无障碍审计工具

[English](README.md) | 中文

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![WCAG 2.2](https://img.shields.io/badge/WCAG-2.2%20Level%20AA-green.svg)](https://www.w3.org/TR/WCAG22/)
[![CI](https://github.com/zipei-a/a11y-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/zipei-a/a11y-audit/actions/workflows/ci.yml)

零依赖的静态无障碍检测工具。扫描 HTML、JSX/TSX、Vue、Svelte 源码，依据 **WCAG 2.2 Level AA** 标准检测可访问性问题，并输出按严重程度排序、可直接修复的报告。

## 为什么需要这个工具

让 AI "检查无障碍性"通常只会得到一段模糊的描述，让它猜行号和对比度则会产生幻觉。本工具通过两个机制解决这个问题：**确定性代码检测**（机器能可靠发现的问题）+ **结构化人工审查清单**（只有人才能判断的问题，如替代文本质量、焦点顺序、链接上下文含义）。最终输出一份开发者可以直接使用的报告：每个问题都映射到具体的成功准则，按严重程度排序，给出精确位置和修复建议。

## 自动检测项目

内置检测器 ([scripts/audit.py](scripts/audit.py)，仅需 Python 3 标准库) 可识别：

- 缺少 `alt` 属性的图片/图片按钮/图像映射区域 (1.1.1)
- 缺少程序化标签的表单控件 (3.3.2 / 1.3.1)
- 缺少无障碍名称的链接和按钮，以及 "click here" 等通用文本 (2.4.4 / 4.1.2)
- 内联样式中对比度不足的文本 (1.4.3)
- `<html>` 缺少 `lang` 属性 (3.1.1)
- 禁止缩放的 viewport 设置 — `user-scalable=no`、`maximum-scale=1` (1.4.4 / 1.4.10)
- 标题层级跳跃和缺失/重复的 `<h1>` (1.3.1)
- 缺少 `title` 的 frame/iframe (4.1.2 / 2.4.1)
- 正值 `tabindex` (2.4.3)
- 自动播放的音视频 (1.4.2)
- 重复 `id` 破坏 label/ARIA 关联 (1.3.1 / 4.1.2)

支持 **HTML、JSX/TSX、Vue、Svelte**，理解 `className`/`htmlFor` 等 JSX 语法，并将 `alt={caption}` 等动态属性视为已存在（避免误报）。

## 需要人工审查的部分

自动化工具只能覆盖 WCAG 的一部分。本工具会引导完成以下人工审查：

- 替代文本是否有意义（不仅仅是存在）
- 仅靠颜色传达信息 (1.4.1)
- 阅读顺序和焦点顺序 (1.3.2, 2.4.3)
- 键盘可操作性和焦点陷阱 (2.1.1–2.1.2)
- 可见焦点指示器 (2.4.7)
- 400% 缩放下的回流 (1.4.10)
- 表单错误标识 (3.3.1/3.3.3)
- WCAG 2.2 新增标准：目标尺寸 (2.5.8)、焦点不被遮挡 (2.4.11)、无障碍认证 (3.3.8)、冗余输入 (3.3.7)

完整清单见 [references/wcag-checklist.md](references/wcag-checklist.md)。

## 快速开始

**Claude Code / Agent 环境** — 将文件夹放入 skills 目录：

```bash
mkdir -p ~/.claude/skills
cp -r a11y-audit ~/.claude/skills/
```

或放在项目内 `.claude/skills/a11y-audit/` 提交后团队共享。

**独立命令行使用：**

```bash
python3 scripts/audit.py path/to/file-or-dir      # 人类可读输出
python3 scripts/audit.py src/ --json               # JSON 格式输出
python3 scripts/audit.py index.html --level A      # 仅检测 Level A
```

发现 blocker 时退出码为 `1`，否则为 `0` — 适合集成到 CI 流水线。

## 输出示例

```
$ python3 scripts/audit.py examples/bad-page.html

Accessibility audit — 1 file(s) scanned, target standard WCAG 2.2 Level AA
3 blocker(s) · 2 warning(s) · 0 advisory(ies)

[BLOCKER] SC 1.1.1 (Level A)
  examples/bad-page.html:8  <img src="hero.png">
  Problem: Image has no alt attribute; screen readers announce nothing useful.
  Fix:     Add alt="..." describing the image, or alt="" if decorative.
```

## 项目结构

```
a11y-audit/
├── SKILL.md                   # Claude skill 指令 + 报告模板
├── scripts/
│   └── audit.py               # 零依赖静态检测器
├── references/
│   └── wcag-checklist.md      # WCAG 2.2 A/AA 标准 + 人工审查清单
├── examples/
│   └── bad-page.html          # 包含典型无障碍问题的演示页面
├── .github/
│   └── workflows/
│       └── ci.yml             # CI: 跨 Python 3.8–3.13 自动测试
├── CONTRIBUTING.md            # 贡献指南
├── LICENSE                    # MIT 许可证
└── README.md
```

## 局限性

- **仅静态标记。** 不执行 JavaScript，动态渲染内容、实时 ARIA 状态、模态框焦点管理和 SPA 路由变化不在检测范围内。
- **自动化检查大约覆盖 WCAG 的三分之一到一半。** 人工审查清单是审计的重要组成部分，不是可选项。
- **对比度检测**仅限内联样式中可解析的颜色；CSS 类、外部样式表或 JS 设置的颜色无法识别。
- **不是法律合规认证。** 辅助 WCAG 合规，但不能替代 ADA、Section 508 或 EAA/EN 301 549 的法律审核。

## 参与贡献

欢迎提交 Issue 和 PR — 尤其是低误报率的新检测规则和标准映射修正。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

[MIT](LICENSE)
