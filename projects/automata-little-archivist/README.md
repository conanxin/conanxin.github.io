# The Little Archivist / 小档案员 — Web Preview

**在线地址**: https://conanxin.github.io/projects/automata-little-archivist/

---

## 项目来源

源项目: automata-little-archivist（OpenSCAD 设计文件所在的仓库，未公开）；网页部分的源码就在这个目录里。  
这是一个 AI × Automata × Narrative Artifact 的数字原型项目。

---

## 版本

| 版本 | 核心能力 |
|------|----------|
| **[v0.7](https://conanxin.github.io/projects/automata-little-archivist/v0_7/)** | **氛围层** — 桌子、灯、书和窗光；约十分钟过完一天；字幕、声音、透明外壳与拆解 |
| [v0.6](https://conanxin.github.io/projects/automata-little-archivist/v0_6/) | 工程视图 — 逐项调整零件、动作和状态 |
| [v0.5](https://conanxin.github.io/projects/automata-little-archivist/v0_5/) | 公开演示 — 快速开始、一键预设、诊断信息 |
| [v0.4](https://conanxin.github.io/projects/automata-little-archivist/v0_4/) | 叙事状态机 — 五种状态、自动循环、平滑过渡 |
| [v0.3](https://conanxin.github.io/projects/automata-little-archivist/v0_3/) | 呼吸动作模拟 — 五种呼吸曲线，可调相位、速度、幅度 |
| [v0.2](https://conanxin.github.io/projects/automata-little-archivist/v0_2/) | 零件显隐、拆解视图、零件说明 |
| [v0.1](https://conanxin.github.io/projects/automata-little-archivist/v0_1/) | 单个零件的旋转缩放 |

想看它活着，从 **v0.7** 开始；想看它怎么工作，去 **v0.6**。做法和可调参数见 [v0_7/README.md](v0_7/README.md)，v0.6 的修正记录见 [v0_6/README.md](v0_6/README.md)。

---

## 技术栈

- Three.js r160 (local files in `vendor/three-0.160.0/`)
- 静态 HTML/CSS/JS
- 无后端
- STL 模型在浏览器中实时渲染，共享文件在 `assets/models/`

---

## 已知限制

- 运动是解释性的，不是物理仿真
- 状态机基于计时器，不是真实 AI agent
- 无传感器输入
- 浏览器渲染性能取决于设备

---

## 后续计划

- 打印验证：物理组装测试
- 凸轮轴孔与主轴方向、底座基准面需要先在设计文件里定下来，再谈打印

---

*"小档案员不是为了服务你而存在的。它在为自己阅读。"
"这种独立性，是陪伴感的基础。"*
