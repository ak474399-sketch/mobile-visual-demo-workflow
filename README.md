# 移动 App 视觉 Demo 保姆流程

让没有设计、开发经验的用户，在AI引导下从规格zip与参考截图，逐步完成页面、高清图标、独立动画和可安装视觉Demo。

**交付终点：可安装的视觉交互Demo与源码交接。** 真实文件操作、后端、系统服务、广告/统计/归因、支付和上架不自动包含。

- [小白完整操作手册](USER_GUIDE.md)：准备材料、每步该说什么、看哪里、如何反馈和验收。
- [AI执行入口](SKILL.md)：阶段、边界、证据与引用规则。
- [详细阶段参考](references/01-intake-and-scope.md)：资料盘点、视觉与素材、动画、构建/交接、返工案例。
- [台账与检查脚本说明](references/06-state-schema.md)。
- [验证范围](VALIDATION.md)：脚本和流程实际检查了什么、没有证明什么。

## 在Codex使用

把整个仓库作为目录安装到 `$CODEX_HOME/skills/mobile-visual-demo-workflow`（没有设置CODEX_HOME时通常为 `~/.codex/skills/`）。保留SKILL.md、references、scripts和assets的相对结构；已有同名目录先检查差异，不能直接覆盖用户修改。

不熟悉安装时，把下面这句话发给你的AI：

```text
请从 https://github.com/ak474399-sketch/mobile-visual-demo-workflow 安装这个skill。
先检查是否已有同名版本，不覆盖我的已有修改。安装完成后确认实际路径和可用文件。
```

新会话使用：

```text
请使用 $mobile-visual-demo-workflow。
我会提供规格zip和截图参考，请先检查必填项，缺项只帮助补齐，带我逐步制作可安装的视觉Demo。
我是新手，由你执行；每次交包同步源规格进度，生成、设计确认、接入、测试和用户验收分别记录。
```

如果当前会话的skill列表尚未刷新，可开新会话，或请AI直接读取安装目录的SKILL.md。不要只因克隆命令成功就宣称宿主已识别skill。

## 在其他AI平台使用

把[USER_GUIDE.md](USER_GUIDE.md)和当前阶段需要的references交给AI，使用手册中的“跨AI平台启动提示”。平台没有本机文件、图像生成、原生构建或设备工具时，只能完成它实际支持的部分，必须明确缺口。

## 六模块结构

![六模块总览](assets/guide/00-overview.png)

1. 全局规范：边界、模块、默认生成批次与确认范围。
2. 必备依赖：[具体 GitHub 地址与安装位置](references/08-dependencies.md)。
3. 整体流程：阶段退出条件与每个模块的小流程。
4. 输入内容：12项必填，规格zip与截图参考缺一不可。
5. 提示词规范：[16类通用问题、方案、提示与示例](references/07-prompt-cases.md)。
6. 验收规范：预览、图标、回填、原生、模拟器、真机、模块与回归。

严格开工检查：`python3 scripts/check_project.py /absolute/project/workflow/project.json --inputs`。未齐备时只允许盘点补资料，不能开始设计、生成或实现。zip内已有截图可以引用归档成员，无需重复上传。

## 首次使用与升级

版本3.0.0，台账schema_version=2。zip必须由用户提供，不自动代拟规格包。先看[首次安装、工程落地、平台和迁移](references/09-first-run-and-platforms.md)，再看[源映射、模块关卡和最终验收字段](references/10-state-v2-details.md)。2.0台账不能直接继承为当前完整验收。

候选检查--delivery、全部接入--require-complete、最终验收--final是三种不同结论。无真机可交候选，但不能通过最终验收。设备结果只统计绑定当前包/修订/安装的记录。双端分别建台账。

## 为什么分阶段

先把参考资料变成清单和交互，再确认代表页与视觉规范；独立素材合格后统一一级页；二级页按模块跑闭环；动画独立审核后接入原生页面；最后对照实际实现并构建/安装。

这能减少常见返工：低清图集硬切、假透明、主体大小不一、页面样式各一套、动画只有静图、旧入口/旧包混用、截图数冒充页面数。

阶段内自动推进；用户可选择逐项、模块或批量验收。它不会把每一次编辑变成一次确认，也不会把“全部通过”扩大为SDK或生产发布授权。

## 仓库内容与运行要求

- 中文手册、AI执行说明与十份按需参考。
- 十份项目文档/状态模板。
- 六个可调用检查工具，另有四个内部共用模块。
- 离线合成数据测试；不含实际产品的图片、APK、用户资料或凭证。

元数据及普通PNG检查使用Python 3.9+标准库；JPEG/WebP等截图编码按需使用Pillow实际解码。实际生成图片、动画、Flutter构建与设备测试需要宿主具备相应工具；本仓库不会自动安装这些工具或连接业务SDK。

```sh
python3 -m unittest discover -s tests -v
python3 scripts/init_demo.py --help
python3 scripts/check_project.py --help
```

检查工具只核对它们实际测量的元数据、PNG像素和文件哈希，不证明视觉质量、用户原话真实性、App真实能力或平台审核通过。
