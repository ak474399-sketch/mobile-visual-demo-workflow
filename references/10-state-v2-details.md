# schema_version=2的可执行台账细节

由AI维护，用户不需要手填JSON。所有示例编号/日期/哈希均为字段说明，不能冒充真实确认。基础输入、产物和库存见06；首次使用、目录与迁移见09。

## 阶段依赖

scope→representative→assets→recomposition→primary→modules；motion在representative确认后可独立准备；candidate依赖primary/modules/motion，handoff依赖candidate。每个前置阶段必须有真实通过/免审/不适用确认；删除requires不能绕过，脚本保留必要依赖底线。没有二级模块/位图/动画的阶段用not_applicable，并记录原因和绑定该阶段的用户确认，不默默删除。

scope/criteria必须为当前项目的真实非空内容。对当前阶段运行--stage只检查可否进入，不替用户批准该阶段。记录stage approved/waived/not_applicable都要有approval_id和对应gates。

## 源规格完整性映射

source_review包含：zip_sha256、complete、approval_id、files、units。

- files逐个覆盖zip内非系统元数据文件：{member,sha256,role,reviewed,reason}。role为requirements/reference/context/excluded；非requirements须解释原因。未分类、遗漏文件、重复文件、哈希变化都会阻止覆盖确认。
- units是独立源条目清单，一项对应一个规范化页面组/弹窗/动画/外部载体/通知：{id,member,locator,category,target}。locator写章节、表格行或具体位置；category与inventory分类相同；target是唯一库存ID。相同页面多处描述合并成一个条目，相关定位补在说明，不能虚增分母。
- 排除功能仍映射到in_scope=false且写原因的库存条目。未映射源条目不能消失，target留空时校验失败并保留在源总数。
- 新增用户范围用origin=user_decision、locator、approval_id，确认gates包含scope_addition；不篡改原zip。其余units默认origin=zip。
- requirements文件必须有源条目，库存每项必须有源定位；complete=true还需用户确认覆盖清单，确认gates包含source_review且绑定盘点文件。

脚本能核对文件、指纹、分类和映射，不能自动证明AI已读懂所有章节。用户应在scope确认时检查覆盖清单；文件被错误分类为context等语义问题仍需人工发现。

## 模块小流程

modules为列表，每项：

```json
{
  "id": "home",
  "revision": 1,
  "targets": ["P01"],
  "gates": {
    "preview": {"status": "not_started", "approval_id": null},
    "icons": {"status": "not_started", "approval_id": null},
    "recomposition": {"status": "not_started", "approval_id": null},
    "native": {"status": "not_started", "approval_id": null},
    "module": {"status": "not_started", "approval_id": null}
  }
}
```

状态为not_started/in_progress/ready_for_review/approved/blocked/not_applicable。每个原生条目唯一归属一个功能模块，公共组件通过代码复用而不是重复计页面。

preview→icons→recomposition→native→module；后一步不能绕过前一步确认。仅不需要新位图的icons允许not_applicable，并有原因和用户确认；回填复现仍检查代码图标、文字与布局。模块完整确认前必须有当前模拟器与真机证据；无设备保持blocked，不把候选交付阻塞成所有工作停止。

各关卡确认沿用approvals结构，gates包含“模块ID:关卡”，targets含模块{id,revision}并绑定实际产物；native/module还须build_id等于当前包。改模块、目标页面或素材/布局时提高受影响revision并重开受影响关卡，不能保留过期确认。

执行例子（在技能目录，路径由AI换成实际绝对路径）：

```sh
python3 scripts/check_project.py /absolute/project/workflow/project.json --root /absolute/project --module-id home --module-gate icons
```

## 当前设备验证

validations每项：id、platform(android/ios)、environment(widget/browser/emulator/device)、build_id、package_sha256、module_id、module_revision、targets([{id,revision}])、at、result(passed/failed)、evidence([产物ID])。模拟器/真机还必须有device_id，证据至少一项kind=device_capture或device_report。

构建记录builds补platform；installations补platform和environment。验证仅在当前包、包哈希、模块/页面修订、平台及对应设备安装回读一致时计为当前通过。安装字段application_id/version/installed_sha256和证据也要匹配。iOS中installed_sha256表示已核对的来源构建身份指纹：Simulator .app可使用归档文件/清单指纹并在证据说明；无法确认来源时不填猜测值，不计通过。

旧verified_on只保留历史，不决定当前计数。切包或改revision时报告不会自动继承设备/App用户通过；历史测试可保留，当前需按影响补验。report_progress本身不读取真实设备，也不能代替check_project核对本地证据文件哈希。

## 三种检查不能混用

|命令|能说明|不能说明|
|---|---|---|
|--inputs|必填声明和文件检查合格|范围确认、可以跳过后续关卡|
|--delivery|当前候选身份与交付资料合格；可带明确待验项|已安装、真机通过、最终用户验收|
|--require-complete|本版库存全部已接入|设计/设备/用户验收全部通过|
|--final|本平台当前包的全模块设计、接入、模拟器、真机、App验收、回归和用户确认记录齐备|真实业务、另一平台、生产发布或证据语义一定真实|

regressions每项：build_id、modules(全部模块ID)、result、paths(实际回归路径)、evidence(产物ID)、approval_id。最终确认记录gates含final且绑定当前build_id；candidate阶段已确认后--final才可通过。纯文档或元数据检查无法证明App真实运行，必须保留真实工具/设备证据。
