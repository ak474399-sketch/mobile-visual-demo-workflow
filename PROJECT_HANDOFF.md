# PROJECT_HANDOFF

最近更新：2026-12-02。版本1.0.0；涉及AI执行说明、小白手册、六份阶段参考、八份模板、五个CLI检查工具与离线测试。范围是通用移动App视觉Demo，从zip/截图到设计、独立素材/动画、原生页面、可安装候选和源码交接；真实业务/SDK/生产不自动包含。

用户明确要求同时交付可安装skill与小白手册，并公开上传GitHub，不使用Gitea。公开仓库已创建：https://github.com/ak474399-sketch/mobile-visual-demo-workflow 。源码分支main，版本由VERSION标识；最终提交以远程分支回读和交付记录为准。此项目为skill/文档交付，无服务端生产部署。

验证：17项离线单元测试、五个CLI串联的临时合成项目检查、skill结构验证通过；一张已有RGBA源图只读兼容性检查通过，未复制该图。详细边界见VALIDATION.md。没有用新skill生成全新Flutter工程或做新设备/SDK验收。

## 目录与入口

- SKILL.md：Codex执行入口，按阶段加载references。
- USER_GUIDE.md：给小白的完整中文步骤、提问、可复制提示与验收方法，其他AI平台可直接阅读。
- references/：资料范围、视觉素材、动画、构建交付、返工案例、状态字段。
- assets/templates/：空状态和项目文档骨架；模板不代表阶段完成。
- scripts/：Python3.9+标准库工具，只读检查或显式创建文档，无联网/Git/SDK/设备调用。
- tests/：合成离线测试，不包含真实产品数据或凭证。

当前源码目录也是本机安装目录；迁移时保留整体结构。其他机器安装到其CODEX_HOME/skills下同名目录，新会话刷新技能列表；已有安装先比对用户修改，不能直接覆盖。

## 测试与再发布

运行python3 -m unittest discover -s tests -v，以及python3 tests/forward_smoke.py。必要时运行宿主skill-creator的结构验证；本仓库不依赖其绝对路径。新增脚本应做行为验证，不能只检查标题或关键字。

后续修改更新版本、手册、相应测试与验证范围。项目使用本地main分支；发布提交以git log及远程SHA为准。不要将本机缓存、构建包或真实项目资料加入仓库。

## 凭证与权限

运行、测试、使用模板：无需业务凭证或API key，无环境变量或秘密配置文件。

GitHub推送：需要操作者本人已授权的GitHub账户及仓库写权限。认证由GitHub CLI管理，使用gh auth status核对账户；本次环境工具报告凭证位于系统keyring。其他机器自行通过gh auth login --hostname github.com配置系统凭证存储，按CLI提示确认权限，再配置Git认证；不能复制本机令牌。仓库只包含非敏感的公开账户/URL，不记录令牌值或凭证URL。

生产/商店签名/Firebase/Meta/广告：本skill无需、不提供、不读取。若未来项目扩展真实能力，必须为该具体项目独立确认环境、配置、授权和验证流程，不从当前公开仓库继承。

## 后续事项

等待真实用户使用反馈。公开仓库可见性、默认分支和提交需在推送后回读；不会从命令开始或本地提交成功推定远程已完成。后续按真实使用反馈迭代，不将本skill视为真实功能或正式发布已完成的证明。
