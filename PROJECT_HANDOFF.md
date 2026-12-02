# PROJECT_HANDOFF

最近更新：2026-12-02。版本3.0.0，台账schema_version=2。涉及阶段与模块门槛、规格映射、当前包验证、最终验收、首次就绪、工程/平台/迁移说明。用户明确要求zip保持必选；缺失停止，不自动代拟替代规格。验证：41项离线单元/CLI回归、原五CLI串联、本机preflight入口和skill结构检查通过。待处理：真实新项目试用、双端实际工具链/设备验证；本轮未生成或安装App。

## 仓库、入口与环境

用户已授权公开上传GitHub，已有远程：https://github.com/ak474399-sketch/mobile-visual-demo-workflow 。沿用main，VERSION记录版本；最终提交以远程回读及交付回执为准。此仓库是skill/文档，无服务端部署，不包含真实产品素材、安装包或凭证。

- SKILL.md与USER_GUIDE.md：六模块入口与中文小白手册。
- references/：十份按需说明；09为首次安装、路径、工程落地、平台与迁移，10为台账v2的具体字段。
- assets/templates/：十份项目状态/文档模板，含DEPENDENCY_CHECK.md与SOURCE_MAP.md；初始化不创建App或Git。
- assets/guide/：七张原创教学SVG/PNG，沿用已检查资源，不是App或设备证据。
- assets/dependencies.json：公开依赖来源；本机第三方副本与上游未逐字比对，无需重复建镜像。
- scripts/：六个CLI（preflight/init/scan/inspect/report/check）及四个共用模块；元数据/普通PNG为Python3.9+标准库，其他截图编码按需Pillow实际解码。脚本不联网/安装/Git/设备/SDK操作。
- tests/：合成隔离测试；真实业务、设备或用户确认不从这些测试继承。

## 当前规则与续接

1. zip和截图均必选，名称、语言、用途、平台、范围、视觉、验收、路径、Git决定等输入齐备后才设计/生成/实现。ZIP必须用户提供，不自动重写规格绕过。
2. 本工作流统筹唯一主台账；Flutter依赖仅辅助工程/控件/构建/设备，不复制十阶段台账，不自动启用默认SDK。
3. 必要阶段依赖不可删除；modules逐组记录preview/icons/recomposition/native/module确认。旧确认不能自动拆成多个已通过关卡。
4. source_review逐个归档成员分类并建立独立源条目→库存定位；未映射/未分类保留，不能缩小分母。语义完整性仍需用户确认。
5. validations绑定当前build_id、包哈希、模块/页面修订、平台和对应安装回读；旧verified_on只保留历史。改包/改修订按影响补验。
6. --delivery是候选交付，--require-complete是全部接入，--final是本平台当前包完整验收。无真机可继续独立工作与交候选，module保持blocked，不能通过--final。
7. Android/iOS分别台账、身份、签名、包和验证；both只作讨论输入，不能作为单一交付身份。路径说明见09，命令要区分技能目录与App目录。

## 运行、测试与迁移

```sh
python3 -m unittest discover -s tests -v
python3 tests/forward_smoke.py
python3 scripts/preflight.py --platform android
python3 scripts/check_project.py --help
```

源码目录也是本机安装目录。迁移机器保留结构，新会话刷新技能列表；已有安装先比对，不直接覆盖本地修改。2.0台账保留原件，按09补schema2字段、源映射、模块关卡及当前验证；不能只改版本数字，不能伪造历史授权。init拒绝覆盖已有文档。完整语义字段示例见10。

后续修改同步版本、验证范围、手册、测试和交接。ZIP只纳入Git跟踪源码与教学资源，排除.git、缓存、个人路径、产品资料和秘密；解压后复验，推送后回读远程提交。详情见VALIDATION.md。

## 凭证与权限定位

- 使用/测试本仓库：无需业务凭证、API key、环境变量或秘密配置；preflight不调用外部服务。
- 图片生成、Flutter和设备：使用宿主授权工具与当前项目独立测试身份；安装skill不代表具备实际能力。iOS真机签名需操作者自己的测试签名/配置，不能回退正式身份。
- GitHub推送：操作者本人已登录账户及仓库写权限。通过gh auth status核对，本机GitHub CLI使用系统keyring；其他机器gh auth login --hostname github.com按提示配置。不得复制令牌到文档/终端输出/聊天/Git。
- 生产、Firebase/Meta、广告和商店签名：本skill无需、不提供、不读取；扩展真实能力按具体产品单独确认。测试不复用其他产品或正式配置，商业限制不得从案例继承。
