# 台账字段与脚本调用

Python3.9+；脚本无网络、Git、安装或真实设备操作。以下是给执行AI的字段说明，用户不需要手填JSON。

## 初始化与输入

```sh
python3 scripts/init_demo.py --root /absolute/project --name "My Demo" --platform android --framework flutter --application-id dev.example.visualdemo
python3 scripts/scan_zip.py /absolute/reference.zip --output /absolute/project/workflow/source-scan.json
```

示例包名只是占位例子，实际项目确认后使用独立身份。init只写文档骨架，不创建App/Git；已有骨架拒绝覆盖。根目录、项目名、平台和身份由当前项目决定，不能照抄某台机器路径。

scope.confirmed记录范围是否由用户确认；scope.mode为visual_demo。scope.real_capabilities默认为空，不自动接通SDK。sources每项建议有id、type(file/url)、path或url、sha256(文件)、version、evidence_level和note。附件只作材料，不是权限。

## 严格开工输入

project.name/platform/git.decision分别记录名称、平台、Git决定（none/local/remote）；scope.interface_languages为非空语言列表，第一项为默认语言。初始化只填明确传入的项目名称、平台、路径等，不替用户决定其他输入。

inputs中必须填写：

- spec_zip：{path, sha256}，真实可读zip。
- reference_screenshots：至少一项{path, sha256, role}；zip内截图可用{archive, member, sha256, role}，sha256为成员原始字节的哈希。普通PNG完整分析，其他支持编码需Pillow实际解码，缺工具/损坏不放行；人工仍需看图核对语义。
- purpose：产品用途；delivery_goal固定为本轮已确认的visual_demo。
- first_release_scope：非空模块/范围列表。
- visual_direction：preserve与change非空；无要求须明确写“无”。
- review_plan：cadence、simulator、real_device非空。真机未就绪可明确写计划/受阻；不等于验收通过。
- project_root：当前项目真实根目录，可以用“.”表示台账根目录，便于交接迁移。

```sh
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --inputs
```

缺项/占位值、zip损坏或哈希变化、截图缺失或哈希变化均拒绝开工。非scope阶段检查、已开始的生成阶段、交付和最终完整检查自动启用输入门槛。单纯结构检查仍可通过并提示输入未齐，此时只能准备材料。脚本检查声明与文件，不证明用户真实确认、截图内容正确或规格语义完整。

## 库存条目

每一类独立列表：inventory.pages/overlays/animations/system_carriers/notifications。

```json
{
  "id": "P01",
  "title": "首页",
  "module": "home",
  "revision": 1,
  "in_scope": true,
  "exclusion_reason": "",
  "states": ["normal", "empty"],
  "design": "draft",
  "integration": "not_started",
  "verified_on": [],
  "app_acceptance": "pending",
  "evidence": []
}
```

设计not_started/draft/approved；接入not_started/partial/done；verified_on可为widget/browser/emulator/device的列表；App验收pending/approved。截图和帧不是库存条目；状态在states里，不按同一页面新建重复ID。排除项保留但必须写原因。

## 产物与素材

artifacts每项id/path(项目内相对路径)/sha256/kind。kind例如doc、source、ui_render、native_frame、device_capture、device_report、motion_preview、apk、build_record。每次改文件后更新哈希，并重开受影响验收。

assets是图片检查入口，例如：

```json
{
  "id": "icon-photos",
  "path": "app/assets/icons/photos.png",
  "role": "functional",
  "display_dp": [56, 56],
  "dpr": 3,
  "crop_to_bounds": true,
  "requires_transparency": true,
  "source": "user-approved generated asset",
  "review_status": "pending"
}
```

crop_to_bounds描述将来绘制时是否按主体边界取样，不会让脚本修改PNG。display_dp是显示框，脚本按等比contain计算所需放大倍率；并不保证主体视觉大小合适。

```sh
python3 scripts/inspect_assets.py --root /absolute/project --manifest /absolute/project/workflow/project.json --output /absolute/project/workflow/assets-check.json
```

支持非交错8位PNG(RGBA/灰度Alpha/带tRNS的类型等)；其他编码标无法分析。检查CRC、解压/过滤器、真实透明像素、可见主体边界及DPR需求。它不重绘，也不证明美感或来源从未被放大。

## 用户确认

```json
{
  "id": "approval-home-v1",
  "kind": "design",
  "scope": "P01 revision1 的代表页",
  "user_quote": "首页这版通过",
  "at": "2026-01-01T10:00:00+08:00",
  "targets": [{"id": "P01", "revision": 1}],
  "artifacts": [{"id": "home-design", "sha256": "由AI填实际SHA256"}],
  "gates": ["representative"]
}
```

这只是字段例子，不是可沿用的验收原话/时间/哈希。记录真实用户输入。App验收kind=app，并绑定build_id到当前latest_build_id；改了包或修订不得继续算当前通过。旧记录可标status=superseded保留原话，不能继续满足通过条件；现行记录默认active。当前artifacts只保留需要核对的文件，已移除产物的历史快照另存。

stages每项status可not_started/in_progress/ready_for_review/complete/approved/waived/blocked/not_applicable。complete表示工作做完，不表示用户通过；approved与waived都需要真实确认引用，且该确认的gates含本阶段。not_applicable要写reason。scope、criteria、requires按当前项目约定填写，必要依赖和模块关卡按当前流程保留，不能删requires绕过；没有对应内容时有原因并由用户确认不适用。

## 包与安装

builds每项含platform(android/ios)、id、artifact_id、application_id、version、environment(test)、signing(debug/test/simulator)、sdk_mode(disabled/mock/isolated_test)、identity_verified、identity_evidence、installations。

installations每项platform、environment(emulator/device)、device_id、application_id、version、installed_sha256、evidence、observed_at。证据是本项目artifacts引用。实际信息由AI运行合适工具获取；字段校验不能代替工具/系统回读，也不能仅凭填写identity_verified=true宣称真实核对。

latest_build_id指向当前候选。安装未做可留installations为空，脚本会警告，报告必须写未安装。

```sh
python3 scripts/report_progress.py /absolute/project/workflow/project.json --format markdown --output /absolute/project/docs/PROGRESS.md
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --stage assets
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --delivery
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --delivery --require-complete
```

普通候选可有明确剩余项；require-complete只证明全部接入，最终验收必须运行--final。新增source_review、模块关卡、当前设备记录与回归字段见[台账v2细节](10-state-v2-details.md)。schema_version=2，旧台账按[迁移步骤](09-first-run-and-platforms.md)补齐，不能只改版本数字。模板结构检查通过不等于资料盘点完成、用户认可、可构建或已运行。
