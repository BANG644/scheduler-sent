<div align="center">

English | [中文](README_zh.md)

# Scheduler Sent

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![PyQt5](https://img.shields.io/badge/PyQt5-GUI-41CD52?style=flat-square&logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
[![Version](https://img.shields.io/badge/Version-1.0.0-blue?style=flat-square)](#)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)](#)

> **智能定时屏幕点击器，带可视化 GUI** — 按计划自动执行鼠标点击、键盘输入和屏幕交互。内置坐标采集、防检测随机抖动、窗口定位。

</div>

---

## 为什么需要 Scheduler Sent？

你有没有遇到过这种情况：AI 编程工具（Copilot、Cursor、Claude……）触发了使用限额，停止工作——而冷却期到了你却不在电脑前？**Scheduler Sent** 让你的工作流永不停歇：它帮你点"继续"、输入提示词、发送消息，全部按你设定的定时器自动完成。

但它不只是为 AI 工具设计的。任何需要**重复、定时屏幕交互**的场景——自动刷新页面、刷课、填表单、UI 测试——Scheduler Sent 都能搞定。

---

## 亮点

- **可视化坐标采集** — 全屏遮罩 + 十字准星，鼠标点击直接获取坐标，不用手动查像素
- **多种定时模式** — 间隔执行（每 N 分钟/小时/天）、一次性指定时间、每天固定时间
- **防检测随机抖动** — 随机时间偏移（±N 分钟），自动点击不会被系统识别为脚本
- **窗口定位** — 执行前自动激活并置顶指定窗口
- **动作序列** — 链式多个动作：点击 → 输入文字 → 按回车 → 等待 → 循环
- **最大执行次数** — 设定间隔任务最多执行几次后自动停止
- **暗色主题 UI** — 精致的高对比度暗色界面，长时间使用不疲劳
- **剪贴板输入** — 通过系统剪贴板粘贴文本，可靠支持中文和 Emoji
- **Fail-Safe 保护** — 鼠标移到屏幕角落即可立即中断任务

---

## 快速开始

### 前置条件

- Windows 10/11
- Python 3.9+

### 安装

```bash
git clone https://github.com/BANG644/scheduler-sent.git
cd scheduler-sent
pip install -r requirements.txt
```

### 运行

```bash
python main.py
```

或者在 Windows 上双击 `启动.bat`。

---

## 使用方法

### 1. 创建任务

点击工具栏的 **"+ 新建任务"**，给任务取个名字。

### 2. 设置定时计划

选择三种模式之一：

| 模式 | 适用场景 | 示例 |
|------|----------|------|
| **间隔执行** | 重复任务，可加随机抖动 | 每 2 小时 ±10 分钟 |
| **指定时间** | 在某个时刻执行一次 | 2026-04-15 14:30 |
| **每天定时** | 每天同一时间执行 | 每天 09:00 |

### 3. 添加动作

从四种动作类型构建执行序列：

| 动作 | 功能 |
|------|------|
| **输入文字** | 通过剪贴板粘贴文本 + 可选按回车 |
| **点击屏幕** | 左键/右键/双击指定坐标 |
| **按键操作** | 单键或组合键（如 `ctrl+enter`） |
| **等待延迟** | 动作间暂停 |

### 4. 采集坐标（不用猜！）

添加点击动作时，点击 **"采集坐标"** 按钮。屏幕冻结为暗色遮罩 + 十字准星——直接点击目标位置即可，坐标自动填入。

### 5. 定位窗口（可选）

勾选 **"执行前激活指定窗口"**，输入窗口标题关键词（如 `Visual Studio Code`）。工具会在执行动作前自动将该窗口置顶。

---

## 功能详情

### 调度引擎

基于 [APScheduler](https://apscheduler.readthedocs.io/)，支持三种触发器：

- **IntervalTrigger** — 可配置抖动（随机偏移），避免固定间隔被检测
- **DateTrigger** — 精确到秒的一次性触发，过期自动移除
- **CronTrigger** — 每天固定时间重复

### 窗口激活

通过 `pywin32` 按标题关键词查找并激活窗口（大小写不敏感部分匹配）。处理最小化窗口、焦点限制、多显示器等场景。

### 动作执行器

每个动作在后台 `QThread` 中运行，UI 不会卡顿：
- `pyautogui.FAILSAFE` — 鼠标移到 (0,0) 即可中止
- 通过 `pyperclip` 剪贴板粘贴实现 Unicode 文本输入
- 每个动作可配置 0–30 秒的执行后延迟
- 实时进度回调

### 数据持久化

任务保存到 `tasks.json`，完整序列化所有字段，包括抖动设置、窗口目标、执行次数等。

---

## 项目架构

<details>
<summary>点击展开查看项目结构</summary>

```
scheduler_sent/
├── main.py                 # 入口、日志、崩溃处理
├── models.py               # Task & Action 数据类 + 序列化
├── storage.py              # JSON 读写任务数据
├── scheduler_engine.py     # APScheduler 封装（间隔/一次性/每日）
├── automation.py           # pyautogui 动作执行器 + 窗口激活
├── tests.py                # 端到端测试套件（13 组测试）
├── requirements.txt        # Python 依赖
├── 启动.bat                 # Windows 双击启动脚本
├── ui/
│   ├── __init__.py
│   ├── main_window.py      # 主窗口：任务表格、工具栏、调度器开关
│   ├── task_dialog.py      # 任务编辑器：定时计划、窗口、动作序列
│   ├── action_dialog.py    # 动作编辑器：输入/点击/按键/等待
│   ├── capture_overlay.py  # 全屏坐标采集遮罩
│   ├── window_picker.py    # 窗口列表选择器
│   └── styles.py           # 暗色主题样式表
└── LICENSE
```

**数据流**：`main.py` → `MainWindow` 从 `storage.py` 加载任务 → `SchedulerEngine` 注册触发器 → 触发时 → `TaskRunThread` 调用 `automation.execute_actions()` → 通过 `pyautogui` 执行动作

</details>

---

## 运行测试

```bash
python tests.py
```

运行 13 组端到端测试，覆盖模型序列化、存储读写、调度引擎、抖动、窗口定位、边界情况等。

```
============================================================
  scheduler_sent — 端到端测试
============================================================
  ✅  task name preserved
  ✅  4 actions preserved
  ✅  jitter task next_run in reasonable range
  ...
  结果: 42/42 通过 ✅
============================================================
```

---

## 使用场景

| 场景 | Scheduler Sent 如何帮助 |
|------|------------------------|
| **AI 工具限额** | 定时在冷却期结束后自动发送"继续工作"指令 |
| **自动刷课** | 按间隔点击翻页，模拟学习进度 |
| **表单自动填写** | 序列动作：点击输入框 → 填数据 → 提交 |
| **UI 压力测试** | 重复点击序列，测试 UI 稳定性 |
| **终端/Kiosk 重置** | 每天定时刷新或重置显示屏 |
| **批量文件操作** | 打开应用 → 点击按钮 → 等待 → 重复 |

---

## 局限性

> 透明的限制说明，帮你判断是否适合你的场景。

- **不是屏幕阅读器** — 盲点击，不检测屏幕内容或响应视觉状态
- **目前仅支持 Windows** — 窗口激活为 Windows 专属，macOS/Linux 支持计划中
- **不是 OCR/识别工具** — 坐标为绝对像素位置，不感知 UI 元素
- **无网络功能** — 纯本地鼠标/键盘自动化，无 HTTP/API 集成

---

## 路线图

- [ ] macOS 和 Linux 支持（平台专属窗口激活 API）
- [ ] 基于截图的条件触发（特定图片出现时才点击）
- [ ] 任务导入/导出（JSON 文件分享任务配置）
- [ ] 系统托盘最小化（后台静默运行）
- [ ] 多显示器坐标辅助
- [ ] API/Webhook 触发模式（外部事件驱动任务）
- [ ] 桌面 Agent 模式 — 持续屏幕监控 + 智能自动响应

---

## 贡献

欢迎贡献！请随时提交 Pull Request。

1. Fork 本仓库
2. 创建功能分支（`git checkout -b feature/amazing-feature`）
3. 提交更改（`git commit -m 'feat: add amazing feature'`）
4. 推送到分支（`git push origin feature/amazing-feature`）
5. 发起 Pull Request

---

## 许可证

本项目基于 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

---

<div align="center">

**Made with Claude Code**

</div>
