# Phân quyền LED Enterprise

## 1. Cách hệ thống quyết định quyền

Một **User** có thể mang nhiều **Role**. Frappe cộng các quyền cho phép của những Role đó. Một **DocType** đại diện cho một loại chứng từ, ví dụ Work Order. **DocPerm** là quyền trên loại chứng từ. Khi site có **Custom DocPerm**, Frappe dùng tập quyền tùy chỉnh của DocType đó. Bootstrap P01 giữ các hàng của Role khác khi thêm quyền LED.

**User Permission** giới hạn bản ghi được chọn hoặc truy cập, ví dụ Company và Warehouse, tùy các Link field và kiểm tra của endpoint. **Workspace/Page Permission** quyết định quyền vào lối điều hướng. **Backend Authorization** tiếp tục kiểm tra hành động, Role, chứng từ nguồn và phạm vi dữ liệu. Ví dụ Shop Floor có Submit Job Card trên DocPerm nhưng khi submit, ERPNext còn yêu cầu Write trên Work Order liên quan.

Ma trận dưới đây là cấu hình ở permlevel 0 cho từng **Role LED đứng riêng**. Phần kiểm thử ghi riêng các hành vi đã chạy dưới tài khoản mẫu. Tài khoản có thêm Role, DocShare, Workflow, User Permission hoặc Custom Role có thể có kết quả khác.

## 2. Mười LED Business Roles

| Role | Trách nhiệm và nhóm nghiệp vụ ERPNext | Desk của app và giới hạn chính |
|---|---|---|
| LED Sales Officer | Selling. Tạo Customer, tạo và submit Sales Order. | Không vào LED Planning Workspace theo Role này. Account chỉ Select. |
| LED Demand Planner | Manufacturing/Demand. Tạo và submit Sales Forecast native, tạo và quản lý LED Forecast Version. | LED Planning Workspace. Không vào MTS hay Production Control Page và không duyệt MRP. |
| LED Production Planner | Planning. Production Plan, Material Request, MTS Preview/Transfer, tạo MR Draft từ recommendation đã duyệt. | LED Planning, MTS Inventory Planning, Production Control. Không tự Approve/Reject, không có Work Order Create/Submit hoặc SLE Read. |
| LED Production Manager | Manufacturing. Tạo và submit Work Order, kiểm tra và submit Job Card, Approve/Reject recommendation. | LED Planning và Production Control. Không dùng MTS hay tạo MR mới bằng Role này. |
| LED Purchasing Officer | Buying. Tiếp nhận MR, RFQ, Supplier Quotation, PO và Supplier. | LED Planning Workspace và Read Claim. Không có quyền tạo Purchase Receipt. Account chỉ Select. |
| LED Warehouse Officer | Stock. Purchase Receipt, Stock Entry, giữ dấu vết nhập/xuất/chuyển/xuất sản xuất. | LED Planning Workspace. Không tạo PO hoặc thực hiện Review MRP. Account chỉ Select. |
| LED Shop Floor Operator | Manufacturing. Ghi thời gian và số lượng trên Draft Job Card. | LED Planning và Production Control. Không Compare Capacity, không có Work Order Write hay Stock Entry Create. |
| LED Master Data Manager | Stock/Manufacturing master. Item, BOM, Operation, Workstation và Warehouse. | LED Planning Workspace. Không submit Sales Order, Work Order hoặc chứng từ kho. |
| LED Auditor | Đọc chứng từ nghiệp vụ và bằng chứng planning trong phạm vi được phép. | LED Planning Workspace. Không ghi hoặc phê duyệt. Không có SLE Read trong ma trận. |
| LED System Administrator | Role để phân công quản trị ở cấp dự án. | Có mặt trong danh sách Role của Workspace và hai Page. Không có DocPerm hoặc quyền API quản trị riêng trong ma trận. E2E chưa gán Role này cho user. |

Các nhóm Sales, Buying, Stock và Manufacturing ở trên mô tả phạm vi nghiệp vụ theo DocType đã cấp. P01 không ép mở toàn bộ Workspace native hoặc bỏ Module Profile và thiết lập Desk của từng user. Workspace **LED Planning** có chín Role LED, trừ Sales Officer. Page **Procurement & Payment Planning** (Feature 005) mở cho Planner, Purchasing Officer, Production Manager, Auditor, Accounts User và Accounts Manager. Page **MTS Inventory Planning** liệt kê Planner và LED System Administrator. Page **Production Control** liệt kê Planner, Production Manager, Shop Floor và LED System Administrator. Các Role ERPNext/Frappe tiêu chuẩn vốn có trong metadata vẫn được giữ. Vai trò LED System Administrator không tương đương tài khoản `Administrator` hoặc Role `System Manager`.

## 3. Ma trận chi tiết

`R` Read · `C` Create · `W` Write · `S` Submit · `P` Report · `L` Select. `—` không có quyền được cấp trong hàng Role LED. Không có cấp riêng Cancel, Delete, Export, Amend, Import, Print, Email hoặc Share trong 120 hàng này. Read có thể cho phép chọn Link theo quy tắc Frappe. Account của SA/PO/WH có Select explicit mà không có Read.

SA Sales Officer · DP Demand Planner · PP Production Planner · PM Production Manager · PO Purchasing Officer · WH Warehouse Officer · SF Shop Floor Operator · MD Master Data Manager · AU Auditor · IT LED System Administrator.

<!-- BEGIN P01 MATRIX -->

### Sales và Demand

| DocType | SA | DP | PP | PM | PO | WH | SF | MD | AU | IT |
|---|---|---|---|---|---|---|---|---|---|---|
| Customer | RCW | R | R | R | — | — | — | — | R | — |
| Sales Order | RCWSP | R | R | R | — | — | — | — | R | — |
| Sales Forecast | R | RCWSP | R | R | — | — | — | — | R | — |

### Planning

| DocType | SA | DP | PP | PM | PO | WH | SF | MD | AU | IT |
|---|---|---|---|---|---|---|---|---|---|---|
| Production Plan | — | — | RCWS | R | — | — | — | — | R | — |
| Material Request | — | — | RCWSP | RP | RP | R | — | — | R | — |
| LED Forecast Version | — | RCW | R | R | — | — | — | — | R | — |
| LED MRP Run | — | R | RCW | RW | — | — | — | — | R | — |
| LED Replenishment Claim | — | — | R | R | R | — | — | — | R | — |
| LED MTS Allocation | — | — | R | R | — | — | — | — | R | — |

### Procurement

| DocType | SA | DP | PP | PM | PO | WH | SF | MD | AU | IT |
|---|---|---|---|---|---|---|---|---|---|---|
| Supplier | — | — | — | — | RCW | R | — | — | R | — |
| Request for Quotation | — | — | — | — | RCWS | — | — | — | R | — |
| Supplier Quotation | — | — | — | — | RCWS | — | — | — | R | — |
| Purchase Order | — | — | R | R | RCWSP | RP | — | — | R | — |
| Purchase Receipt | — | — | R | R | R | RCWSP | — | — | R | — |

### Manufacturing và kho

| DocType | SA | DP | PP | PM | PO | WH | SF | MD | AU | IT |
|---|---|---|---|---|---|---|---|---|---|---|
| Work Order | — | — | RP | RCWSP | — | R | R | — | R | — |
| Job Card | — | — | R | RCWSP | — | R | RCWS | — | R | — |
| Stock Entry | — | — | R | R | — | RCWSP | R | — | R | — |
| LED Production Scenario | — | — | RCW | RCW | — | — | R | — | R | — |

### Master Data và kế toán

| DocType | SA | DP | PP | PM | PO | WH | SF | MD | AU | IT |
|---|---|---|---|---|---|---|---|---|---|---|
| Company | R | R | R | R | R | R | R | R | R | — |
| Account | L | — | — | — | L | L | — | — | — | — |
| Item | R | R | R | R | R | R | R | RCW | R | — |
| Warehouse | — | R | R | R | R | R | R | RCW | R | — |
| BOM | — | — | RP | RP | R | R | R | RCWSP | R | — |
| Operation | — | — | R | R | — | — | R | RCW | R | — |
| Workstation | — | — | R | R | — | — | R | RCW | R | — |

<!-- END P01 MATRIX -->

### Phần bổ sung Feature 003 — quyền đọc release control

Ma trận P01 **120 hàng** ở trên giữ nguyên như lịch sử đã chấp nhận. Metadata `LED Operational Release` thêm đúng ba hàng Read cho **LED Production Planner**, **LED Production Manager** và **LED Auditor**, khi DocType mới được cài. Đây là phần bổ sung, không thay thế hay mở rộng các quyền native trong ma trận. Không cấp Create, Write, Submit, Cancel hoặc Delete release control cho các Role này.

Backend còn kiểm tra Company, active run, run lịch sử và các MR trong manifest mà người đọc được phép truy cập. Thiếu quyền một nguồn bảo vệ dẫn tới từ chối đọc control, không trả JSON, số đếm hay link ẩn. Bản ghi authority chỉ được service ghi với private intent và release context; REST/save trực tiếp không cấp authority. Quyền Read control không cấp quyền activation, review hoặc tạo MR.

Feature 01 đã có ba hàng metadata trên `LED Forecast Evaluation`, nằm ngoài ma trận P01: **LED Demand Planner** có Read/Create, **LED Production Planner** có Read và **LED Production Manager** có Read. Feature 003 giữ nguyên các quyền này và thống kê riêng; chúng không phải ba quyền release control mới. Quyền của các Role chuẩn Manufacturing Manager/System Manager tiếp tục theo metadata và không nằm trong số hàng Role LED.

### Phần bổ sung Feature 005 — đề xuất mua và lịch tiền

Ma trận 120 hàng giữ nguyên. Các quyền sau nằm trong nhóm riêng của `tools/rbac.py`, được `apply_procurement` áp dụng và `verify` đếm là **procurement_rows=9**. Hiện chỉ mới áp dụng trên site kiểm thử cô lập.

| DocType | Role | Quyền |
|---|---|---|
| LED Procurement Proposal, cấp 0 (nhu cầu, ngày, lượng, nhà cung cấp) | Planner, Purchasing Officer, Production Manager, Auditor | Read |
| LED Procurement Proposal, cấp 1 (giá, số tiền, lý do) | Purchasing Officer, Production Manager, Auditor | Read |
| LED Supplier Order Rule, trong Company của user | Purchasing Officer | Read, Create, Write |
| LED Supplier Order Rule, trong Company của user | Production Manager, Auditor | Read |
| Item Price, Payment Terms Template | Purchasing Officer | Read |
| Purchase Order | **Accounts Manager (Role native)** | Read |

- Không Role nào có Create, Write hoặc Delete trên đề xuất. Mọi thay đổi đi qua service.
- Planner không nhận giá từ đề xuất. Accounts User và Accounts Manager không mở được đề xuất, chỉ thấy số tiền dự kiến trên lịch tiền.
- Người bàn giao, sửa hoặc gửi một bản đề xuất không được tự duyệt, kể cả khi có nhiều Role.
- Loại tiền mà user không có quyền đọc chứng từ gốc được ghi là không có quyền và tổng bị ẩn, không hiển thị bằng 0.
- Accounts Manager chỉ có quyền Read đối với Purchase Order. Quyền này không kèm Export, Create hay Submit. Để lập Payment Entry cho PO, user vẫn cần quyền đọc các chứng từ liên quan theo ERPNext. Trên site cô lập, Role này đứng riêng không đọc được Item, nên phiếu chi được lập bởi user có cả Accounts User và Accounts Manager.

## 4. Ai thực hiện từng bước

**ERPNext Native Baseline.** Sales submit Sales Order. Planner lấy nhu cầu SO và tạo Production Plan, tính nguyên liệu và submit MR. Production Manager tạo và submit Work Order từ Plan, ERPNext tạo Job Card Draft. Purchasing chuyển MR Purchase đã submit sang RFQ/Supplier Quotation khi áp dụng, rồi PO. Warehouse nhận Purchase Receipt. Sau khi có vật tư và WO đã submit, Warehouse tạo Stock Entry chuyển sang WIP. Shop Floor ghi thời gian và số lượng, Manager submit Job Card, sau đó Warehouse submit Stock Entry Manufacture. Auditor đọc các chứng từ thuộc quyền. Sales Forecast native là nhánh riêng. Có đường sang Master Production Schedule nhưng Role Demand Planner hiện thiếu Create MPS. Forecast không tự sinh Production Plan.

**ERPNext + led_planning.** Demand Planner xem trước và lưu bản nháp LED Forecast Version. Manufacturing Manager hoặc System Manager có quyền phù hợp phê duyệt và xác nhận fallback nếu có. Planner chạy Preview trên MTS và Transfer theo digest để tính LED MRP Run. Trong Feature 003, operational profile mặc định tắt. Khi profile đã được chứng minh và cho phép sử dụng, reviewer activate một run/revision cho Company rồi Approve/Reject recommendation; Planner có quyền native Create MR tạo draft trong batch được duyệt của revision đó. Calculated/Approved what-if không tự cấp quyền tạo draft. Service ghi Claim và lịch sử liên kết, dùng Claim để đối chiếu và chống trùng. Từ MR Draft, việc submit MR và thực thi mua hàng, tồn kho, sản xuất thuộc ERPNext native. Hai chuỗi được kiểm thử trên các bộ chứng từ riêng.

## 5. Guard backend, service và dữ liệu

| Đường gọi | Quyền và điều kiện |
|---|---|
| Preview / Save / Approve Forecast Version | LED Demand Planner xem trước và lưu bản nháp với quyền Create và quyền đọc nguồn. Manufacturing Manager hoặc System Manager có quyền phù hợp phê duyệt qua hành động riêng. |
| `mts.preview`, `mts.create_mrp` | LED Production Planner có Create LED MRP Run, đọc Company/Forecast và các Warehouse được chọn. Warehouse là leaf đang hoạt động, cùng Company. Kiểm tra BOM, Item và chứng từ nguồn. Với Planner giới hạn, User Permission bất kỳ khiến MTS từ chối vì phép tổng hợp chưa hỗ trợ lọc hoàn chỉnh. Direct ERPNext snapshot ngoài MTS vẫn bị chặn cho Planner. |
| `activate_operational_release`, operational review | System Manager, Manufacturing Manager hoặc LED Production Manager có Write Run và quyền đọc đầy đủ Company/warehouse/nguồn. Run ERPNext Calculated hợp lệ, ngày hiện tại, profile đã chứng minh; một active run/revision cho mỗi Company. Review gắn quyết định và nghĩa vụ của revision; MM dùng Purchase Warehouse, MTS hiện dùng đúng snapshot `fg_warehouse`. Planner không tự Review hoặc sửa review JSON qua save API. |
| `create_recommendation_draft`, `create_material_purchase_requests` | Actor thuộc nhóm issuer được phép, có Write Run và native Create MR, đọc Item/Warehouse/Company và nguồn. Cần active revision, review đúng nghĩa vụ và nguồn hiện tại, private creation context. Mỗi batch 1–50 dòng; batch sau chỉ được chuẩn hóa các đầu ra Draft nguyên trạng đã chứng minh của revision hiện tại. Thiếu Create MR không tạo Draft mới. Exact retry chỉ trả draft đã có quyền đọc và chứng minh đúng Claim, lượng, parent/child; không tạo thêm coverage. |
| `production_control`, `capacity_by_day`, `compare_capacity` | Planner và Manager được vào luồng. Shop Floor được monitoring/capacity theo ngày, không Compare. API kiểm tra Company và các nguồn như WO, Job Card, Workstation, Warehouse, Stock Entry và BOM tùy nhánh. Dữ liệu lịch và sức chứa chưa rõ có thể bị chặn. |
| Scenario, nghiên cứu và quản trị run | Scenario calculate kiểm tra Write rồi từ chối mô hình coarse qua controller/API, không tính hoặc lưu. Input/baseline/result lịch sử giữ nguyên byte và chỉ đọc. Research EXP API vẫn dựa vào các Role chuẩn được hard-code và Company demo. Linked Plan và invalidation vẫn giới hạn theo guard quản trị; Linked Plan không có đường tạo draft dự phòng. Membership trên Workspace không cấp thêm quyền API. |

Stock Ledger Entry không được cấp Read trực tiếp cho Planner. MTS có thể đối chiếu SLE trong service nội bộ sau khi kiểm tra đầy đủ Claim, approval, MR và chứng từ nguồn. Service chỉ đọc projection cần thiết cho đúng Claim, không mở quyền đọc toàn bộ MRP Run lịch sử. Preview và Run của Planner giữ kết quả tổng hợp, digest và phạm vi hoạch định. Dữ liệu SLE và trace thô không được trả về. Các hook của Run kiểm tra scope và bảo vệ bằng chứng lịch sử khi đọc form, REST/list và Report View.

Operational profile mặc định tắt; form giữ nhãn unavailable khi profile không đủ điều kiện. Role hợp lệ hoặc cờ client không thay thế bằng chứng source/schema/site. Operational review/activation/creation từ chối User Permission hạn chế thay vì tổng hợp thiếu scope. Generic ERPNext, Snapshot, Linked Plan và ngày hoạch định cũ không được tạo draft qua đường dự phòng. Source hỗ trợ phát hành tăng dần bằng cách loại riêng MR Draft và Claim nguyên trạng đã xác minh của đúng revision khỏi phép so sánh nguồn trong proof reader có khóa; mọi thay đổi nguồn bên ngoài vẫn được kiểm tra. Thay đổi lifecycle/allocation hoặc delta từ nguồn đã submit bị chặn nếu chưa chứng minh bảo toàn. Chuyển revision chỉ khi nghĩa vụ cũ đã được chứng minh tất toán. Các mô tả này không thay thế kết quả kiểm thử native hoặc nghiệm thu tích hợp.

Claim và Allocation có quyền đọc cho một số Role. Các thao tác ghi service nội bộ có guard riêng và không phải quyền ghi trực tiếp của user. Với Claims đã tất toán, receipt đã có trong Bin không được cộng lại vào nguồn cung. Claim thiếu, scope mâu thuẫn, approval không khớp hoặc SLE không xác minh được dẫn tới từ chối hoặc Needs Review.

## 6. Phân tách nhiệm vụ

- **Bắt buộc trong API.** Planner không tự Approve recommendation, Manager không tạo MR mới bằng Role này, Purchasing không lập Purchase Receipt, Shop Floor không ghi Stock Entry và Auditor không ghi chứng từ.
- **Native Job Card.** Shop Floor ghi Draft. Manager submit vì ERPNext gọi lưu Work Order khi submit Job Card. Manager có Create/Write/Submit Job Card và vẫn có thể sửa Draft. Bàn giao hai người là phân công nghiệp vụ, chưa có Workflow ép người ghi và người submit phải khác nhau.
- **Native mapping.** Production Plan → MR dùng cơ chế nội bộ bỏ qua DocPerm đích trong ERPNext. Hãy giữ bất biến chỉ Planner có Write Plan trong nhóm LED và Role đó có Create/Submit MR. Plan → WO và PO → Purchase Receipt giữ kiểm tra Create đích. WO → Stock Entry có thể dựng Draft trong bộ nhớ, nhưng việc lưu vẫn kiểm tra Create.
- **Cancel.** Các Role LED trong ma trận không có Cancel. Nếu cần luồng sửa hoặc hủy đã submit, phải thiết kế phê duyệt riêng.

## 7. Giới hạn theo site

- Tại E2E đã kiểm tra có một Company demo, không có User Permission hay Workflow tùy chỉnh. P01 không tự cấp user, Company hay Warehouse scope. Trên site nhiều Company, cần xác minh quyền thực tế của từng user. MTS Planner hiện từ chối nếu có User Permission thay vì dùng tổng hợp chưa hỗ trợ scope hạn chế.
- P01 tái tạo RBAC của app và các DocType trong ma trận. Role kế thừa hoặc cấp thêm, Account/Company shares và quyền Desk riêng của site cần quản trị độc lập. Verify báo drift của hàng LED chưa khai báo, Page thêm Role ngoài chuẩn hoặc Workspace có override.
- Native Forecast/MPS, cancel, phân tách hai người trên Job Card và các guard quản trị nêu ở trên không được mở rộng trong release này. Quyền vào Desk không đảm bảo quyền gọi backend.

## 8. Triển khai và verify

1. Dùng Bench Frappe/ERPNext v16 có Python phù hợp với `custom_apps/led_planning/pyproject.toml`. Đăng ký app với Bench theo setup hiện hành, trỏ source app về `$LED_RELEASE/custom_apps/led_planning`. Với source overlay mới, cài package editable bằng `./env/bin/python -m pip install -e "$LED_RELEASE/custom_apps/led_planning"`, tạo liên kết `apps/led_planning` tới cùng thư mục và thêm tên `led_planning` một lần vào `sites/apps.txt` của Bench đích.
2. Tạo hoặc chọn site đích. Cài ERPNext trước, rồi `bench --site "$SITE" install-app led_planning` một lần cho site mới. Khi nâng phiên bản, chỉ cập nhật checkout app đã đăng ký. Chạy `bench --site "$SITE" migrate` để nạp DocType và Page/Workspace metadata.
3. Từ thư mục Bench đích, chạy P01 và verify. Với site đang có master data, sao lưu cấu hình và dùng `--rbac-only`.

```sh
./env/bin/python "$LED_RELEASE/scripts/led_manufacturing_p01.py" --bench "$PWD" --site "$SITE"
./env/bin/python "$LED_RELEASE/scripts/led_manufacturing_p01.py" --bench "$PWD" --site "$SITE" --verify
```

`--verify` chỉ đọc và giữ **roles=10, permission_rows=120, navigation_records=3** cho baseline. Trường **forecast_evaluation_rows=3** ghi riêng ba hàng Feature 01 khi DocType đó đã cài. Với schema Feature 003 đã cài, trường **operational_control_read_rows=3** ghi riêng ba quyền Read bổ sung; không đổi lịch sử 120 hàng. Khi cả hai DocType có mặt, verifier kiểm tra chính xác tổng 126 hàng Role LED tương ứng, gồm 120 baseline + 3 Evaluation có trước + 3 release control mới. Đây là điều kiện kiểm tra cấu hình, không phải xác nhận Feature 003 đã được nghiệm thu hoặc profile được bật. Có thể dùng `--master-data-only` cho foundation native riêng. Foundation hiện giữ Fiscal Year 2026 của bộ demo. P02 và P03 tiếp tục là bước master data demo, không phải điều kiện tiên quyết của RBAC. P01 xử lý cùng transaction cho quyền và metadata, giữ quyền của Role ngoài ma trận, và bỏ qua hàng không đổi khi chạy lại. Gán Role cho user theo quy trình quản trị sau verify.

### Bổ sung Features 006–008 (nghiệm thu cho trình diễn và nghiên cứu, chưa cho vận hành)

Không cấp thêm quyền native. Hai DocType mới chỉ có quyền Đọc; mọi thay đổi đi qua service.

| | Đọc | Thao tác qua service |
|---|---|---|
| Production Control | Planner, Production Manager, Shop Floor (như trước) | – |
| LED Production Replan | Planner, Auditor; Production Manager trừ bản Nháp | Planner lập, gửi, rút. Production Manager khác người lập duyệt, từ chối, hủy |
| LED Production Exception | Planner, Production Manager, Auditor: cả bảy loại. Purchasing: PO trễ. Warehouse: thiếu vật tư, lệnh trễ, PO trễ, cần kiểm tra. Shop Floor: như Warehouse trừ PO trễ | Vai trò phụ trách hoặc Production Manager nhận việc, ghi chú. Planner, Production Manager kiểm tra lại. Không ai đóng tay |

`rbac.verify()` đếm riêng các hàng mới ở trường **production_rows=9** khi hai DocType đã cài.

### Bổ sung hành trình tích hợp 001–008 (chờ chủ dự án nghiệm thu)

Không thêm, không bớt quyền nào.

- **Tạo Work Order từ Production Plan.** Production Manager có quyền tạo Work Order nhưng chỉ Đọc Production Plan. Nút gốc của ERPNext gửi lại cả Production Plan nên đòi quyền Ghi và từ chối Manager. App thay thao tác của nút này, cho người dùng không có quyền Ghi, bằng cùng hàm native chạy trên bản đã lưu. Máy chủ vẫn kiểm tra quyền Đọc Production Plan và quyền Tạo Work Order.
- **Planning Origin** dành cho Planner, Production Manager, Manufacturing Manager và System Manager, chỉ đọc. Chứng từ nào người dùng không đọc được thì tên bị ẩn. Warehouse và Shop Floor bị từ chối.

### Bổ sung Feature 009 – Giá thành sản xuất (nghiệm thu cho trình diễn và nghiên cứu, quyền xem giá chỉ cho site demo)

Không cấp thêm quyền native. DocType mới chỉ có quyền Đọc; mọi thay đổi đi qua service.

| | Được làm |
|---|---|
| Trang Production Cost | Xem: Production Manager, Auditor, Manufacturing Manager, System Manager. Planner, Purchasing, Warehouse, Shop Floor, Sales bị từ chối ở trang và ở API |
| LED Standard Cost Baseline | Đọc: Master Data Manager, Production Manager, Auditor. Lập và bỏ bản nháp: Master Data Manager, Manufacturing Manager. Duyệt: Production Manager hoặc Manufacturing Manager, khác người lập |

Trang từ chối toàn bộ câu trả lời khi người xem thiếu quyền Đọc ở Company, Work Order, BOM, một kho, một phiếu kho hoặc một Job Card của lệnh.
Người có nhiều vai trò xem được nếu một vai trò được phép. Thu hồi vai trò đó thì bị từ chối ngay ở yêu cầu sau.
`rbac.verify()` đếm riêng ở trường **cost_rows=3** khi DocType đã cài.

**Quyền native không đổi và rộng hơn trang này.** Planner, Warehouse và Shop Floor vẫn đọc được BOM (có giá) và Stock Entry (có giá trị). Purchasing đọc được BOM, bảng giá, đơn mua và phiếu nhận.
Vì vậy không được nói các vai trò này không thấy giá nào trong ERPNext. Chủ dự án chỉ chấp nhận danh sách vai trò ở đây cho site demo `led-f009-demo.localhost`, chưa phải quyền vận hành.

## 9. Nguồn và kết quả kiểm thử

- [P01 Master Data](../scripts/led_manufacturing_p01.py) và [ma trận RBAC](../custom_apps/led_planning/led_planning/tools/rbac.py).
- [MTS request scope](../custom_apps/led_planning/led_planning/services/mts_access.py), [MRP run read scope](../custom_apps/led_planning/led_planning/services/mrp_access.py) và [Claim approval verifier](../custom_apps/led_planning/led_planning/services/mts_claim_approval.py).
- [Native Baseline và BPMN](../custom_apps/led_planning/docs/P0-06-native-baseline.md), [RBAC UAT](../scripts/led_rbac_p0_uat.py), [MTS entry probe](../scripts/led_rbac_p0_mts_probe.py), [P0-04](../custom_apps/led_planning/led_planning/tests/mts_phase2_e2e.py), [P0-05](../custom_apps/led_planning/led_planning/tests/integrated_workflow_e2e.py) và [P0-06](../custom_apps/led_planning/led_planning/tests/native_baseline_e2e.py). E2E cần các fixture đã chuẩn bị và luôn rollback giao dịch thử.
- P0-07 kiểm thử trực tiếp ngày 18/11/2026 trên Frappe v16 checkout `49789a1` và ERPNext v16 checkout `495380b`. Site cài từ database sạch tái tạo 10 Role, 120 DocPerm và ba Page/Workspace. Lần chạy P01 thứ hai không thay đổi quyền. Có 45 kiểm tra quyền hiệu lực với user tạm của cả 10 Role, đã rollback tài khoản và lượt gán Role.
- Chạy lại với source release trên E2E. Native 44/44, Integrated 52/52, P0-04 23/23, RBAC UAT 44/44, MTS entry 4/4. Regression app 138/138. Verify E2E hiện hữu khớp 120 hàng và ba cấu hình Desk.
