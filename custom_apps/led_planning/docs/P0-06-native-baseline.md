# P0-06 — Native ERPNext Baseline và ranh giới BPMN

Site `led-e2e-test.localhost`. Kiểm thử qua API Frappe và ERPNext v16 dưới danh tính các user LED E2E. Site vẫn cài `led_planning`, nhưng chuỗi native không gọi API nghiệp vụ custom, không dùng MRP Run, LED Forecast Version, Claim hoặc Allocation. Các chứng từ kiểm thử mang mã riêng và được rollback. 10 Role được kiểm kê, 9 Role có user nghiệp vụ và `LED System Administrator` chưa gán.

## Kết quả và lane

| Lane | Hành động native | Điều kiện và kết quả |
|---|---|---|
| Master Data Manager | Tạo Item nguyên liệu, Item thành phẩm, Warehouse, Workstation, Operation và submit BOM | 1 thành phẩm cần 2 nguyên liệu, có công đoạn lắp ráp. PASS. |
| Sales Officer | Tạo Customer, tạo và submit Sales Order 3 thành phẩm | PASS. Cancel bị từ chối. |
| Demand Planner | Tạo và submit Sales Forecast native | PASS. Forecast không sinh Production Plan. ERPNext có mapping sang Master Production Schedule (MPS), nhưng Role hiện tại thiếu Create MPS và được xác nhận bị chặn. |
| Production Planner | Lấy dòng SO đã submit, tính nguyên liệu trong Production Plan, submit Plan, tạo và submit MR Purchase 6 nguyên liệu | PASS. Planner không tạo hoặc submit được WO. |
| Purchasing Officer | MR đã submit → RFQ → Supplier Quotation → Purchase Order | PASS và giữ liên kết giữa các dòng nguồn. Không gửi email nhà cung cấp trong bài test. |
| Warehouse Officer | Mở PO đã submit, map và submit Purchase Receipt | PASS. Ledger và Bin ghi +6 tại Stores. Purchasing Officer không có Create Purchase Receipt. |
| Production Manager | Mở Plan đã submit, tạo và submit WO | PASS. Submit WO tạo Job Card Draft bằng native. Không có Workflow riêng để Manager phê duyệt Production Plan trên site. |
| Warehouse Officer | Submit Stock Entry “Material Transfer for Manufacture” | PASS. Stores −6 và WIP +6. |
| Shop Floor Operator | Ghi 9 phút và hoàn thành 3 đơn vị trên Draft Job Card | PASS. Submit Job Card bằng Role này bị chặn ở bước ERPNext lưu WO, dù DocPerm Job Card có Submit. |
| Production Manager | Tiếp nhận và submit Job Card đã ghi nhận | PASS. WO cập nhật công đoạn. Job Card Cancel bị từ chối. |
| Warehouse Officer | Sau khi công đoạn hoàn thành, submit Stock Entry “Manufacture” | PASS. WIP −6, Finished Goods +3, WO Completed. ERPNext chặn Manufacture nếu công đoạn chưa hoàn thành. |
| Auditor | Xem chứng từ theo Role | PASS. Thao tác ghi và tạo WO từ Plan mở bị từ chối. |

## Đối chiếu BPMN

| Điểm tách hoặc hợp | ERPNext native | ERPNext + led_planning |
|---|---|---|
| Nguồn nhu cầu | Sales Order đã submit là đầu vào của Production Plan trong chuỗi đã chạy. Sales Forecast → MPS là nhánh riêng. Production Plan hỗ trợ lấy từ Sales Order hoặc Material Request. | LED Forecast Version Approved là đầu vào của MTS. |
| Quyết định bổ sung | Planner tính nguyên liệu theo BOM trong Production Plan và tạo MR. Manager tạo WO từ Plan. | Planner Preview và Transfer sang LED MRP Run. Digest gắn Preview với snapshot tính toán. |
| Phê duyệt | Submit Production Plan và MR do Planner thực hiện. Không có bước Review recommendation. | Production Manager Approve/Reject recommendation. Planner tạo MR Draft từ recommendation đã Approved. |
| Dấu vết nghiệp vụ | SO item, Production Plan item, MR item, WO và các dòng chứng từ liên kết native. | Snapshot và review history của LED MRP Run, cùng Replenishment Claim để theo dõi nguồn và chống trùng Draft. |
| Điểm nhập vào ERPNext để thực thi | MR Purchase đã submit chuyển sang mua hàng. Có thể dùng RFQ/SQ khi cần. WO đã submit và vật tư có sẵn là điều kiện chuyển vào sản xuất. | MR Draft là điểm bàn giao. Bước submit MR và các bước mua, nhận, chuyển kho và sản xuất tiếp theo thuộc ERPNext native. P0-05 đã chứng minh tới MR Draft/Claim; P0-06 đã chạy các bước native trên bộ dữ liệu riêng. |

Khi vẽ BPMN Baseline, đặt hai điều kiện trước Stock Entry chuyển nguyên liệu là WO đã submit và vật tư đã có trong Stores. Sau đó vẽ hai tác vụ riêng cho Shop Floor ghi nhận và Production Manager submit Job Card. Trước Stock Entry Manufacture, đặt điều kiện công đoạn đã hoàn thành. MR Purchase có thể đi qua RFQ/SQ nếu quy trình mua yêu cầu. Nhánh thử đã đi qua cả RFQ và SQ.

## Quyền và điểm cần lưu ý

- Bổ sung **Account Select** cho Sales Officer, Purchasing Officer và Warehouse Officer để ERPNext chọn tài khoản phải thu/phải trả. Các Role này không có Account Read, Export hoặc Write.
- Bổ sung **Job Card Create, Write, Submit** cho Production Manager. WO tự tạo Job Card khi submit. Submit Job Card yêu cầu cập nhật WO bằng quyền Write, nên Manager là người chốt Job Card. Shop Floor giữ quyền ghi nhận trên Draft và không có WO Write. Manager có thể sửa Draft Job Card theo quyền native, nên bước bàn giao này không tự cưỡng chế hai người khác nhau.
- Native `ProductionPlan.make_material_request` đặt `ignore_permissions` cho MR tạo gián tiếp. Test quan sát được hành vi này. Chỉ Planner có Write trên Production Plan trong nhóm LED, và Role đó đã có MR Create/Submit. Giữ bất biến này khi đổi matrix. Quyền Read Plan của Manager không đủ để tạo MR.
- Native Plan → WO và PO → PR giữ kiểm tra Create của chứng từ đích. Work Order → Stock Entry có thể trả về Draft trong bộ nhớ cho Shop Floor có Read WO, nhưng insert bị từ chối.
- Các Role nghiệp vụ không có Cancel. Test gọi Cancel thật trên SO, MR, PR, WO, Job Card và Stock Entry và xác nhận bị từ chối. Không có đường Cancel được ủy quyền trong phạm vi này.

## Chạy lại

Chạy từ thư mục gốc bench:

```sh
env/bin/python scripts/led_manufacturing_p01.py --bench "$PWD" --site led-e2e-test.localhost --verify
env/bin/python -m led_planning.tests.native_baseline_e2e
env/bin/python -m led_planning.tests.integrated_workflow_e2e
```

P01 triển khai cả các quyền bổ sung của P0-06. Dùng `--rbac-only` khi chỉ cập nhật quyền trên site đã có master data. Test workflow luôn rollback và đối chiếu số lượng, dấu vết chứng từ, Bin, Stock Ledger Entry và GL Entry. Chỉ chạy test trên E2E đã chuẩn bị.
