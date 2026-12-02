# PROJECT_HANDOFF

最近更新：2026-12-02。版本2.0.0。涉及六模块执行说明/小白手册、八份参考、严格输入检查、模板、依赖来源与七张教学配图。变更：默认zip与截图缺一不可，统一通用问题分类，明确模块预览→素材→重生成→回填→原生流程与八层验收顺序。验证：21项离线测试、五CLI串联、skill结构、七图渲染检查通过；详见VALIDATION.md。待处理：真实新项目试用反馈；未用新版本生成Flutter工程或做设备/SDK验证。

## 项目与当前入口

用户已明确授权公开上传GitHub，不使用Gitea。已有远程：https://github.com/ak474399-sketch/mobile-visual-demo-workflow 。分支main；VERSION标识版本，实际发布提交以远程回读/交付回执为准。本项目是skill和文档，无服务端部署。

- SKILL.md：六模块AI执行入口。
- USER_GUIDE.md：完整中文操作手册、步骤、复制提示和验收。
- references/：资料/视觉/动画/构建/诊断/台账/16类提示/依赖来源。
- assets/templates/：文档和状态骨架；初始化不等于开工。
- assets/guide/：原创教学SVG与浏览器渲染PNG，不含真实产品素材。
- assets/dependencies.json：已核对公开GitHub地址；各第三方本地副本未与上游逐字比对。
- scripts/：五个CLI与两个共用模块，Python3.9+标准库；无联网、Git、设备或SDK操作。
- tests/：合成离线测试，不含凭证或真实产品资料。

源码目录也是本机安装目录。迁移保留整体结构，新会话刷新技能列表；已有版本先比对修改，不能直接覆盖。所有本轮所列依赖已找到公开上游，无需重复创建第三方镜像仓库。

## 运行与续接

```sh
python3 -m unittest discover -s tests -v
python3 tests/forward_smoke.py
python3 scripts/check_project.py --help
```

使用新项目时先检查inputs及project/scope字段：zip、截图、名称、语言、用途、平台、交付终点、范围、视觉、验收、路径与Git决定。--inputs检查开工门槛；非scope阶段和交付自动启用。基础结构检查可通过并警告缺材料，此时只允许盘点补齐。

1.0.x项目没有inputs字段，升级前保留原台账；补入2.0模板的inputs字段并从已有确认/文件核对填写，不伪造历史授权。schema_version继续为1，严格输入为新增字段规则。project_root可以写“.”方便迁移，文件哈希须按真实来源维护。

重新发布时同步版本、手册、验证范围、交接与测试；公开内容排除个人路径、真实产品素材/配置、APK、缓存与秘密。生成ZIP排除.git及运行缓存，解压后重跑测试与结构检查。

## 凭证与环境

- 使用/运行/测试：无需业务凭证、API key或秘密文件。检查脚本不调用外部服务。
- 图片生成/Flutter构建/模拟器/真机：使用宿主已有工具与当前项目独立测试环境；安装本skill不代表工具已具备。
- GitHub推送：操作者需本人GitHub账户及目标仓库写权限。使用gh auth status核对账户；本次GitHub CLI凭证由系统keyring管理。其他机器自行gh auth login --hostname github.com，按提示配置Git认证，不复制本机令牌。普通日志/文档/Git只保留公开URL，不写令牌或含凭证URL。
- 生产、商店签名、Firebase/Meta/广告：本skill不提供、不读取；扩展真实能力按具体产品另行确认。测试配置不能回退其他产品或正式凭证。

## 授权与验证边界

生成、设计确认、回填、原生实现、模拟器、真机、模块与最终用户验收分别记录。确认绑定当前模块/修订/文件及用户原话，不能从设计通过推定App通过。没有可用真机时允许记录明确安排并继续独立工作，但不能把真机验收计为完成。商业化不在默认Demo范围，任何影响广告行为的规则须对当前产品明确确认。
