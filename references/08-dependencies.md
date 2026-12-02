# 依赖与GitHub地址

核对日期：2026-12-02。以下来源地址通过GitHub只读接口核对为公开仓库；地址可访问不代表本机已安装、工具已可用，或本地所有文件与上游当前分支完全相同。

|依赖|具体地址|入口/定位|本流程用途|
|---|---|---|---|
|主工作流|https://github.com/ak474399-sketch/mobile-visual-demo-workflow|仓库根SKILL.md|六模块调度、严格输入与验收|
|Flutter工作流|https://github.com/ak474399-sketch/flutter-app-development-workflow|skills/flutter-app-development-workflow|Flutter工程/构建/设备验证，仅当前Demo范围|
|UI/UX设计|https://github.com/nextlevelbuilder/ui-ux-pro-max-skill|.claude/skills/ui-ux-pro-max/SKILL.md|默认视觉与布局辅助|
|图像生成说明|https://github.com/openai/skills/tree/main/skills/.system/imagegen|skills/.system/imagegen/SKILL.md|位图生成/编辑；仍需宿主图像工具|
|设计DNA|https://github.com/zanwei/design-dna|根SKILL.md|提取参考风格与设计Token|
|界面精修|https://github.com/pbakaus/impeccable|按仓库当前安装说明选择对应宿主版本|实际界面一致性/精修|

来源依据：设计DNA本机README含作者仓库；界面精修本机安装脚本含作者仓库；UI/UX公开仓库与skill路径可访问；图像生成官方仓库对应系统skill路径可访问；Flutter为用户已有公开仓库，其skill不在根目录。不能因根SKILL.md不存在就误报整个仓库缺失。

本机目录是执行环境定位，不是公开安装来源。每次接手核对实际安装位置/版本，不硬编码某个用户目录。对有本地定制的副本，记录“未与上游逐字比对”，不能承诺克隆上游就是同一副本。

## 依赖预检

AI应给：依赖名称、来源地址、是否已安装、当前需要阶段、可替代方案、缺失影响。还要检查图像工具、文件读取、预览渲染、Flutter/Dart、Android SDK/JDK、模拟器和真机安排。依赖项不要一口气全部加载，按阶段读取。

图像生成说明不是动画模型，也不是API额度授权；默认优先宿主已授权内置工具，CLI/API调用按其配置和用户授权执行。设计skill不是图片生成器；没有出图能力不能用说明文字冒充图片。

## 找不到地址时

1. 查本机README、锁定文件、元数据与已配置远程，确认是否已有上游。
2. 已有来源就登记具体地址，不重复发布第三方拷贝。
3. 确实为本地自有skill且用户授权公开时，检查全部文件/依赖，排除秘密、产品素材、安装包和缓存，再建立指定GitHub仓库。
4. 第三方许可/来源不清时先说明具体缺口，不直接公开搬运；不以“本机存在”推定拥有再发布权。
5. 推送后回读可见性、默认分支和提交SHA，再把实际地址写入依赖表。

本次列出的依赖均找到已有公开地址，未额外搬运第三方skill。本主工作流在用户GitHub仓库维护。

首次安装、能力就绪表和依赖协调见[首次执行](09-first-run-and-platforms.md)。本工作流统筹唯一台账，Flutter依赖不自动引入十阶段/真实SDK；Pillow是部分截图编码的按需本机解码库，不是skill，无需创建镜像仓库。
