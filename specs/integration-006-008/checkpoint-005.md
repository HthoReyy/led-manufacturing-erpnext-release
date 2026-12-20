# Danh mục checkpoint Feature 005

**Trạng thái**: chờ duyệt. Chưa stage, chưa commit.
**Nguồn**: worktree `feature005-specification`, nhánh `005-procurement-cash-flow-planning`, HEAD `486ae41c6d47b2ecf2e16b684d536b9a1144ba43`
**Lập từ**: `git status --porcelain -uall`, 2026-12-20, sau khi cập nhật ghi chú bàn giao

## Nội dung commit

| Nhóm | Số tệp |
|---|---:|
| Tệp đã theo dõi, có sửa | 17 |
| Tệp mới | 61 |
| Tệp đang bị `.gitignore` bỏ qua, cần thêm đích danh (K7) | 1 |
| **Tổng nếu duyệt K7** | **79** |

Danh sách kèm SHA-256 để máy đối chiếu: [checkpoint-005.sha256](checkpoint-005.sha256).

## Cách thực hiện khi được duyệt

1. So lại từng mã băm. Có tệp khác danh mục thì dừng và báo.
2. Thêm **đích danh** từng tệp, không dùng `git add .` hoặc `git add -A`.
3. Kiểm tra vùng stage có đúng danh sách, chạy `git diff --cached --check` và quét mật khẩu.
4. Một commit cục bộ trên nhánh `005-procurement-cash-flow-planning`. **Không push.**

Nội dung commit đề xuất:

```text
feat: add procurement and payment planning (Feature 005)

Accepted on 2026-12-20 for demonstration and research only.
BPMN 04 and the new notes in BPMN 02 and 03 are drafts waiting for review.
The 32 design-review items remain open.
```

## Không đưa vào commit

| Tệp | Lý do |
|---|---|
| `specs/006-*`, `specs/007-*`, `specs/008-*`, `specs/integration-006-008/` | Thuộc nhánh mới |
| `.specify/feature.json` | Trạng thái cục bộ |
| `custom_apps/led_planning/led_planning/public/dist/css/led_planning.bundle.FEATURE02.css` | Tệp sinh ra cục bộ |
| `../verification/` | Bằng chứng và site cô lập, nằm ngoài worktree này |

## Tệp đã theo dõi, có sửa (17)

| Tệp | SHA-256 |
|---|---|
| `.gitignore` | `8873827e066cee9fb284bf174dc42d0cd12a307ec0f7ca032b68a2544b890a2f` |
| `AGENTS.md` | `15e6c57fb4ad3fe6e00270410277bf1cb95aeebfb2efb4d1cbc853932b8961d4` |
| `CLAUDE.md` | `4ef01f53225dedaaefa1d082baa4b38d77225e328c03913e3a91b46282f6684d` |
| `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn` | `77e0c38133901766ff84c8219d33d5b4e211c0b2933246d46b4c797f37145fc5` |
| `INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn` | `ce06215593490c250881b9ac971a361946aeee25f369f16b8ce0e320b6c8f4a8` |
| `custom_apps/led_planning/led_planning/hooks.py` | `4ae940528220283d1194500b667ebd2419597b359d75935cc99d8eed086adfe2` |
| `custom_apps/led_planning/led_planning/led_planning/page/demand_forecast_explorer/demand_forecast_explorer.js` | `6c5f5682c58107921d036868bc3d95f2b9c5eb16f3d9612c3e79c156eeed9f92` |
| `custom_apps/led_planning/led_planning/led_planning/workspace/led_planning/led_planning.json` | `d4d254223c1b7ac93431d42acbbb35ab0dca5db0e244e287ea7dc111207cc441` |
| `custom_apps/led_planning/led_planning/tools/rbac.py` | `a10fd85fb816aa204f96b079f4bad1d77d53b3014226b6264cfd8a3e12581705` |
| `docs/MM_PP_PLANNING.md` | `969b25aaef5c11efad1d6c9b5ad5d15bbdc54d65e9e51341c2d482d5edcf1d62` |
| `docs/ROLE_PERMISSIONS.md` | `34b4baa7f8c2263d59687f6ad6c4e39ddb2a02e64fa5ecddd679393431ed9c13` |
| `docs/project-context/CODE_NAVIGATION.md` | `fcbf4f72a09ab7475344d0287ae0a7d40dd6a8d7bed8e5da22cc2a7c32a0534c` |
| `docs/project-context/CURRENT_STATE.md` | `e6ac64c9a4a40063350c8c7098182dd52ee3db6a9f2789dce23339edfd458ae3` |
| `docs/project-context/DECISION_LOG.md` | `970e22dee4a21d3bc142778e139498008ce745c2bd3181bc27be56e7d626d9da` |
| `docs/project-context/KNOWN_LIMITATIONS.md` | `3eaca55837eabdeb17259cf4519915ed81507598541aaf545510f5e50060deaa` |
| `docs/project-context/SOURCE_INDEX.md` | `eee03f6c2308f327d402a0cfda8c00da1ebc9490adb9cb5ee6ed1d586a4f678a` |
| `docs/project-context/SYSTEM_ARCHITECTURE.md` | `d6902318fd16b254b257165fefe794111d4542f9d80b90dbb59ef6f63003068c` |

## Tệp mới: ứng dụng và kiểm thử (24)

| Tệp | SHA-256 |
|---|---|
| `custom_apps/led_planning/led_planning/adapters/payment_sources.py` | `19fe2a68b97a31462a07db29561407d7c61d6224bc2aa8a02869b9437a105f5d` |
| `custom_apps/led_planning/led_planning/adapters/procurement_planning.py` | `f36f6bc003aa8452f01afa5f00aa0595b3b50c0e50f067100bcfecffdf6045f7` |
| `custom_apps/led_planning/led_planning/adapters/procurement_sources.py` | `0ed4a3ba8fc1b7e7e6d4a66b8a791bbfe4706a7cdec7a7708788debaa995e3c4` |
| `custom_apps/led_planning/led_planning/engine/payment_projection.py` | `821bee49ee5fada06a41aa7034a9d0542b14609180958bbc1f6878a78eae23a9` |
| `custom_apps/led_planning/led_planning/engine/procurement.py` | `d88efddbf9b1dd9d2d2b50e280c5b34345a2a20e82aa85575ddf4caf65d06f44` |
| `custom_apps/led_planning/led_planning/led_planning/doctype/led_procurement_proposal/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `custom_apps/led_planning/led_planning/led_planning/doctype/led_procurement_proposal/led_procurement_proposal.json` | `4155caed1d095b1e9f638dc0255418e853a914b2e296e110c9a8cecab5d3ba4c` |
| `custom_apps/led_planning/led_planning/led_planning/doctype/led_procurement_proposal/led_procurement_proposal.py` | `98e1d516fdd020d1bfa13fee5f5842ca7b8836780a5c4f413578b0f18f76fab2` |
| `custom_apps/led_planning/led_planning/led_planning/doctype/led_supplier_order_rule/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `custom_apps/led_planning/led_planning/led_planning/doctype/led_supplier_order_rule/led_supplier_order_rule.json` | `c46c3624ee3f036c51ea42022fd0c79dce5bbeff743abce6e09dea5030e96f26` |
| `custom_apps/led_planning/led_planning/led_planning/doctype/led_supplier_order_rule/led_supplier_order_rule.py` | `fc12fce06680ccc7477526f22c7c0967bd2110be87d8845e3e68b68f3e0d7b5c` |
| `custom_apps/led_planning/led_planning/led_planning/page/procurement_payment_planning/procurement_payment_planning.js` | `07ce709f4345ce04774df725e0e5be4876841b3f7b34684a0a1be840615e6401` |
| `custom_apps/led_planning/led_planning/led_planning/page/procurement_payment_planning/procurement_payment_planning.json` | `05164153e643c935313c83c995fd4b88bf611fdd17bef4b50323972f3f87af78` |
| `custom_apps/led_planning/led_planning/services/decision_guard.py` | `f7733a2a59d9dbce7037e8ea8d4c6cac1228508e5810ebd78744a3eba8171ce4` |
| `custom_apps/led_planning/led_planning/services/procurement_proposal.py` | `943936f3637f47a679a0a72eeb028364d5fde80e8a4ac705d7685ef9d1aa8d3b` |
| `custom_apps/led_planning/led_planning/tests/feature005_closure_phases.py` | `82cf935452108b1ee8305c7aa7ab2863f68119d24c8f57add543dcf6ba4f1f7f` |
| `custom_apps/led_planning/led_planning/tests/feature005_site_phases.py` | `8caf9d1c79adfaedadb31086b1d76eaa69d280dd20c809dc5ee006fb6fee6de6` |
| `custom_apps/led_planning/led_planning/tests/feature005_site_suite.py` | `bf8b81089871eece5edd3395db6a9e11ca005140c7e42fb6ff569d7a8ca9672a` |
| `custom_apps/led_planning/led_planning/tests/test_decision_guard.py` | `053b025084aff1c23a94eacbaf155f34130c99611528aec55d9b16474b61d5d1` |
| `custom_apps/led_planning/led_planning/tests/test_payment_projection.py` | `9efe61fd20ec122293a227d6d3f69b3bd140e6c0e8f9044072b4e9c6194d6a3d` |
| `custom_apps/led_planning/led_planning/tests/test_procurement_engine.py` | `814f0a46547ebd92d732ef485a691c098832983fc2ad3a66e348177ffdbd3bff` |
| `custom_apps/led_planning/led_planning/tests/test_procurement_planning_ui.js` | `645ed761dcf2d085cadd7dece167ebee2d0088b5cae7b9ff5e2c75b33b36bb2b` |
| `custom_apps/led_planning/led_planning/tests/test_procurement_proposal.py` | `de31766493ddd3684de03aaaf16d00208cdf7a24b85f5e30d62fde354069c264` |
| `custom_apps/led_planning/led_planning/tests/test_procurement_sources.py` | `54feff558e6274bf69657a73b35093d92813a63cc1d8748e5a5d2989ce9d867b` |

## Tệp mới: BPMN và tài liệu (37)

| Tệp | SHA-256 |
|---|---|
| `INTEGRATED/04_INTEGRATED_PROCUREMENT_PAYMENT_PLANNING.bpmn` | `be0fe806c8c9d5b4e4af1994554127e765e31acd6b88b18fe030e71f6275de6b` |
| `docs/project-context/SESSION_HANDOFF.md` | `fdd26e63085fcf586412ee9b1799dcff847a03031988122f13e82561bd699aa5` |
| `specs/005-procurement-cash-flow-planning/ac52-correction-report.md` | `4bc56cdf193b6ed490f92c6225bf42511952e949b963cc3f45482a2449103287` |
| `specs/005-procurement-cash-flow-planning/acceptance-record.md` | `cd2d633ae37e6350a656e98d6fa01676380f93957f9dd7a22d8aa3435fabb945` |
| `specs/005-procurement-cash-flow-planning/acceptance-report-vi.md` | `94c3eb935eb8996f638707f18f7d1504c52b2e34b9adc899e6e1d7a08e92d110` |
| `specs/005-procurement-cash-flow-planning/acceptance.md` | `1ce4a81d1ad0aa07acd49786cb20aa47909434ecca1fdc3ea2a0f598960db4e6` |
| `specs/005-procurement-cash-flow-planning/bpmn-checklist-review-vi.md` | `df97de4f1805fa66305f9d992474ed1eb4b7390c66f0583b8c363b6b720a1f68` |
| `specs/005-procurement-cash-flow-planning/business-approval.md` | `3e210266058fab9244db8b72c47e33882ac0c52a347783262e454818a1c7bec8` |
| `specs/005-procurement-cash-flow-planning/checklists/design-review.md` | `96fa03a6f3fe83d2163cf12f29cc7e6d7990fc3b31650d2c5065a17510a4c8e2` |
| `specs/005-procurement-cash-flow-planning/checklists/requirements.md` | `5bb900cf2a2211546b84176005b2c25076aa81a71eb81ba17fda9b7cf364b852` |
| `specs/005-procurement-cash-flow-planning/checklists/verify_scenarios.py` | `054911fce4693b92f5a83da3df9ebd1aaae332740f0a70b0813e6dbacf3c214e` |
| `specs/005-procurement-cash-flow-planning/contracts/permissions.md` | `c2329c4cc3bfa25deccb825390388f2a9d87b0d3e445a75a657dd9e0023b2b40` |
| `specs/005-procurement-cash-flow-planning/contracts/procurement-planning.md` | `0ca81a35562ae962ed1454b3f8218471a362afa288e58a8df2cbae0e7f62456f` |
| `specs/005-procurement-cash-flow-planning/convergence-review.md` | `03c3b48a2aeb861692615aa546a1b289b6ed3a8e3e454178974bf2f832d27068` |
| `specs/005-procurement-cash-flow-planning/data-model.md` | `7c88d26c861261546cce2ccde5e6c82b95b69b19b1b07d40800fa99e2aafc806` |
| `specs/005-procurement-cash-flow-planning/discovery-report.md` | `d147a29b46fc164199c05ac87cab14da19adb1b74eeccdb7b1048079cdcebb78` |
| `specs/005-procurement-cash-flow-planning/final-qualification.md` | `9c2a1209133b38c7bb677836d847d6a72bacc119ae8a9921a330ab6ee4c6d0e6` |
| `specs/005-procurement-cash-flow-planning/integration/access-replay.py` | `954d09153051d23dfbd10d06713900a35a0c0f6345e25e45f03538df5e5be47a` |
| `specs/005-procurement-cash-flow-planning/integration/approval-interrupt.py` | `66e49f2b310f3288c6a8d1dd08a728fab20add5ccf67f35337f79c1ae0e408f4` |
| `specs/005-procurement-cash-flow-planning/integration/browser-replay.py` | `a9c7548b374c9fc0219f8147c71f45349e3e1323e1d719820ed4f2e2ea9780e0` |
| `specs/005-procurement-cash-flow-planning/integration/linked-workload.py` | `35778af7394890cda86f635fedb8570d20c5dcfa8fdeb60cea8e7ea4d1e5e91a` |
| `specs/005-procurement-cash-flow-planning/integration/payment-workload.py` | `a96e1ecacff699e5e99d700faef5592f86b07aa48ba9e3497225d05c7602bc1b` |
| `specs/005-procurement-cash-flow-planning/integration/serve-isolated.py` | `f249a9f86876daddffd6f8ea7f954e251af6619d51a909b6702252e1d130ee00` |
| `specs/005-procurement-cash-flow-planning/native-integration.md` | `fc3dc2ccecaa923206f67f00d12d5fe3e09d04d1d7489a3ec2be50bdecccd5a0` |
| `specs/005-procurement-cash-flow-planning/owner-decision-ac52.md` | `46d428e77b32f94c9aa35f6a5312a54102557bafc155583ef8cd3b0cea169d80` |
| `specs/005-procurement-cash-flow-planning/owner-request.md` | `2cc588dabb9c4965f894c55e55e2d6e71543c7867d12c842d34c4302f97a05e7` |
| `specs/005-procurement-cash-flow-planning/plan.md` | `8353b6573a35392f58edd4f11acb253c2c3f9b1fee53bb67fc62e7e022deca99` |
| `specs/005-procurement-cash-flow-planning/quickstart.md` | `e5248fdf511fa5f614df451dd3f592c2b2c6ab3160e9da57ae4fa07ce269115b` |
| `specs/005-procurement-cash-flow-planning/research.md` | `fb7ec56c5188e773cd5d766faa655fc98018491cd2e9101b9a7129b60a05e788` |
| `specs/005-procurement-cash-flow-planning/review-packet.md` | `58e5429c329978165edfe817521d0a58f1bb6db60f6e0596e47d79e8f44b6d99` |
| `specs/005-procurement-cash-flow-planning/scenarios.md` | `1d7754d77e3a674fbbd4aef70ce275e0a0683cb1403fecda2858135731aa190f` |
| `specs/005-procurement-cash-flow-planning/spec.md` | `149477f3ac32d148d6db8a1fd9830a345cb69f2c51b220b26580885f594bca8b` |
| `specs/005-procurement-cash-flow-planning/tasks.md` | `e846395b3b6243c0a734329c1232e9401f68b793fae76c341de9fb6b1d47ab6a` |
| `specs/005-procurement-cash-flow-planning/technical-approval.md` | `f9c5c55a11ab758df3115b900be346acd97c94e7eb980d862f9b6a6871e2c95e` |
| `specs/005-procurement-cash-flow-planning/technical-review.md` | `f5476b74688623a32e14422834c859fe2069f4a232a30cfef525071b375ca9d3` |
| `specs/005-procurement-cash-flow-planning/traceability.md` | `63631959e0073967a26508ba98b7f7e4f6966a1c9d003bb75224d9b16f1ffe9c` |
| `specs/005-procurement-cash-flow-planning/verification.md` | `d09ec619f2df3e145a4f20dc0b25a83e0cb6f7a8945fc58d444e246e97542231` |

## Tệp thêm đích danh (1)

| Tệp | SHA-256 |
|---|---|
| `scripts/feature005_isolated/provision.py` | `c526ceefd2ab627dc8a255b36eb1fd1c5a571e4233f4257544accb51a65ec9d6` |

Script này chỉ đọc mật khẩu quản trị từ cấu hình devcontainer lúc chạy, không chứa mật khẩu. Các script tương đương của Feature 003 đã được theo dõi trong Git.
