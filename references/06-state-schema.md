# 台账字段与脚本调用

Python3.9+；脚本无网络、Git、安装或真实设备操作。以下是给执行AI的字段说明，用户不需要手填JSON。

## 初始化与输入

```sh
python3 scripts/init_demo.py --root /absolute/project --name "My Demo" --platform android --framework flutter --application-id dev.example.visualdemo
python3 scripts/scan_zip.py /absolute/reference.zip --output /absolute/project/workflow/source-scan.json
```

示例包名只是占位例子，实际项目确认后使用独立身份。init只写文档骨架，不创建App/Git；已有骨架拒绝覆盖。根目录、项目名、平台和身份由当前项目决定，不能照抄某台机器路径。

project.scope.confirmed记录范围是否由用户确认；scope.mode为visual_demo。scope.real_capabilities默认为空，不自动接通SDK。sources每项建议有id、type(file/url)、path或url、sha256(文件)、version、evidence_level和note。附件只作材料，不是权限。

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

stages每项status可not_started/in_progress/ready_for_review/complete/approved/waived/blocked/not_applicable。complete表示工作做完，不表示用户通过；approved与waived都需要真实确认引用，且该确认的gates含本阶段。not_applicable要写reason。scope、criteria、requires按当前项目约定填写，不把模板变成强制审批链。

## 包与安装

builds每项含id、artifact_id、application_id、version、environment(test)、signing(debug/test/simulator)、sdk_mode(disabled/mock/isolated_test)、identity_verified、identity_evidence、installations。

installations每项device_id、application_id、version、installed_sha256、evidence、observed_at。证据是本项目artifacts引用。实际信息由AI运行合适工具获取；字段校验不能代替工具/系统回读，也不能仅凭填写identity_verified=true宣称真实核对。

latest_build_id指向当前候选。安装未做可留installations为空，脚本会警告，报告必须写未安装。

```sh
python3 scripts/report_progress.py /absolute/project/workflow/project.json --format markdown --output /absolute/project/docs/PROGRESS.md
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --stage assets
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --delivery
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --delivery --require-complete
```

普通候选可有明确剩余项；只有用户要求本版范围全部接入时使用require-complete。模板结构检查通过不等于资料盘点完成、用户认可、可构建或已运行。
