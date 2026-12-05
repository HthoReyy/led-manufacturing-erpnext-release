# Demand & Material Planning và MTS Inventory Planning

LED Planning dùng **LED Forecast Version** đã duyệt làm nguồn nhu cầu chung. **Demand & Material Planning** xác định vật tư cần chuẩn bị cho phạm vi dự báo. **MTS Inventory Planning** xác định lượng thành phẩm cần bổ sung trong kỳ. Hai luồng lưu kết quả vào **LED MRP Run** và sử dụng chung BOM adapter, ERPNext stock/supply snapshot và MRP engine.

Demand Planner xem trước và lưu Forecast Version nháp. Manufacturing Manager hoặc System Manager có quyền phù hợp phê duyệt qua hành động riêng và xác nhận fallback nếu có. MM và MTS dùng bản Approved.

## Sử dụng Demand & Material Planning

1. Mở Workspace **LED Planning**, nhóm **Materials Management**, trang **Demand & Material Planning**. Route kỹ thuật vẫn là `demand-forecast-explorer`.
2. Chọn Company, Approved Forecast Version, Finished Goods và From/To Date. Bỏ trống Finished Goods để dùng các mã trong forecast. Chọn Daily, Weekly hoặc Monthly rồi **Apply Filters** để cập nhật biểu đồ, Peak Period, bảng và CSV. Tổng nhu cầu và đơn vị được thể hiện riêng theo từng sản phẩm.
3. Chọn **Plan Materials**. Tab Material Planning giữ các bộ lọc chung. Planning Date dùng ngày hiện tại của site. Chọn các kho hoạch định đang hoạt động và một Purchase Warehouse thuộc nhóm kho đó. Purchase Warehouse là kho nhận hàng cho các draft được tạo từ plan.
4. Chọn **Calculate Material Plan**, xem số mã vật tư, số dòng cần hành động và **Purchase Release Schedule**. Bảng hiển thị Gross Requirement, Allocated Supply, Net Requirement, UOM, Required Date, Release Date và trạng thái từng dòng. **Details** mở nguồn cung, phần request coverage, thành phẩm gốc và các dòng pegging. **Export CSV** xuất các dòng hiện được lọc với số lượng gốc.
5. Dùng **Save Material Plan** để lưu một LED MRP Run. Người duyệt chọn các dòng Purchase và ghi quyết định ở **Review Purchase Recommendations** hoặc **Approve Selected** trên form MRP Run. Người có quyền tạo Material Request chọn các dòng Approved và nhấn **Create Purchase Request**. Mỗi recommendation tạo một draft Purchase với đúng ngày cần hàng. Các draft đã liên kết mở từ MRP Run. Claim giữ liên kết giữa recommendation, draft và run. Run giữ liên kết với Forecast Version.

Preview chỉ tính toán. Khi lưu, máy chủ kiểm tra digest của snapshot để phát hiện thay đổi. Manufacturing recommendations trong run Forecast Material Planning phục vụ phân rã và truy vết BOM. Backend giới hạn review và phát hành của loại run này ở Purchase. ERPNext xử lý việc submit, đặt hàng và nhận hàng.

## Phạm vi nhu cầu và nguồn cung

- MM kiểm tra Company, trạng thái Approved, forecast origin, coverage theo ngày và BOM của mỗi thành phẩm. MM bỏ các target đã qua. Nhu cầu từ Planning Date đến To Date tham gia MRP, kèm số dư Sales Order mở đến To Date. From Date giới hạn kết quả hiển thị theo ngày nhu cầu gốc. Ngày cần vật tư có thể sớm hơn do lead time của các cấp BOM.
- Đối trừ forecast theo cùng Item và ngày giao hàng, dùng logic nhận diện Sales Order, reservation trực tiếp và chứng từ giao hàng đã xác minh của MTS. Phần đơn hàng còn mở chưa được reservation cấp vào demand riêng. Các ngày khác, kho ngoài phạm vi và chứng từ không thuộc phạm vi xác minh không được dùng để đối trừ. Returns và reservation chưa chứng minh được ownership báo lỗi cần xem xét.
- Residual forecast được làm tròn lũy kế theo Item và Stock UOM, sau đó lấy phần tăng của từng ngày. UOM nguyên làm tròn lên một lần trên tổng lũy kế. UOM phân số dùng precision Qty của ERPNext. Snapshot giữ forecast gốc, số lượng đã đối trừ, residual và lượng đưa vào MRP theo ngày.
- MRP dùng tồn khả dụng và receipt hợp lệ tại FG, SFG và RM. Engine phân bổ từng lô nguồn cung một lần trong cùng snapshot. PO đến sau ngày cần vẫn hiển thị là nguồn cung muộn. Hàng nhận đã ghi vào Bin được tính ở tồn kho. Phần PO mở chỉ gồm lượng chưa nhận.
- Purchase Draft và phần chưa chuyển PO của Purchase Request đã submit được đối chiếu riêng theo ngày và Item. Chúng giảm lượng cần **phát hành thêm**, trong khi thiếu hụt vật lý giữ theo engine. Các request liên kết với MM được kiểm tra theo approval, claim, dòng MR và PO/PR. MR không xác minh được cần được xem xét trước khi MM phát hành thêm cho mã liên quan.
- Khi phát hành Purchase từ MM, máy chủ khóa luồng tạo theo Company và lấy snapshot đọc dữ liệu đã commit. Đồng thời, khóa Claim theo phạm vi và định danh nghĩa vụ giữ lịch sử chống trùng. Lần gọi lại cùng recommendation trả về draft đã xác minh. Một run khác dùng coverage hiện có khi tính lại. Nếu tồn hoặc coverage thay đổi sau phê duyệt, cần tính và duyệt kết quả hiện tại. Một lần thao tác xử lý tối đa 50 dòng.

## Phối hợp với MTS

MTS dùng forecast, tồn khả dụng, receipt, cam kết, safety stock và coverage thành phẩm để quyết định New Qty. Giá trị replenishment lead time đặt ngày nhận thành phẩm và tham gia Protection Period. Khi chuyển nghĩa vụ đó sang MRP, lead time của từng Item trong BOM đặt ngày release sản xuất và mua. Mặc định R=7, L=7, H=28 tiếp tục áp dụng.

MTS nhận PO xác nhận hoặc tồn đã nhập từ MM trong kho hoạch định. Purchase Request đã xác minh vẫn là coverage kế hoạch riêng. Claim/Allocation của thành phẩm tiếp tục theo dõi nghĩa vụ của MTS. Run MM đã Calculated chỉ lưu kết quả tính. MRP có thể đề xuất mua bổ sung cho phần thiếu còn lại và kiểm tra lại phần giao nhau với MM khi tạo draft.

MTS hiển thị riêng **Inventory Decisions**, **Replenishment Schedule** và **Material Readiness**. **Decision Ready** nói về quyết định bổ sung. Material Readiness hiển thị dòng thiếu vật tư, request coverage, nguồn cung muộn và release quá hạn. Capacity hiển thị **Not assessed** ở màn hình này.

## Quyền và giới hạn

| Vai trò | Thao tác |
| --- | --- |
| LED Demand Planner | Forecast Version và Demand Forecast theo quyền đọc. |
| LED Production Planner | Tính MM/MTS trong phạm vi nguồn đọc được, lưu MRP Run, phát hành Purchase Draft đã được duyệt khi có quyền Create Material Request. |
| LED Production Manager | Tính nháp MM, xem và review các recommendation theo quyền ghi run. |
| Purchasing Officer | Xử lý Material Request, PO và các bước mua hàng theo quyền native hiện hành. |
| System Manager | Các thao tác quản trị và hoạch định trong phạm vi quyền nguồn. |

Đọc tổng hợp yêu cầu quyền truy cập đầy đủ đến phạm vi đã chọn. Một người dùng có User Permission hạn chế cần chọn quy trình hỗ trợ phù hợp với quyền hiện có. Phạm vi stock/supply là các kho đã chọn, có gộp tồn theo Item. Purchase Warehouse là kho nhận, chưa mô phỏng chi phí hay đường vận chuyển giữa kho.

MRP Run là snapshot và mỗi lần tính chỉ phân bổ trong một run. Kiểm soát khi tạo draft và đối chiếu chứng từ giúp tránh mua trùng trong phạm vi xác minh. Các run độc lập chưa có cơ chế giữ chỗ tồn kho xuyên run. Người dùng cần tính lại trước khi chạy các kế hoạch song song. Giá trị release quá hạn giữ nguyên. Với Required Date đã qua, ERPNext yêu cầu xem lại kế hoạch trước khi tạo request mới.

## UAT trên site hiện hành

1. Mở `http://lmd.localhost:18013/app/demand-forecast-explorer`. Chọn `LED-FC-00005`, `LED-DOWNLIGHT-9W`, 2027-01-01 đến 2027-01-31. So sánh Daily, Weekly, Monthly và CSV. Tổng trước làm tròn là `432.5384414716277241875` Nos.
2. Chọn **Plan Materials** rồi **Calculate Material Plan**. Kiểm tra kho, các KPI, bộ lọc ngày và Details của một dòng chip. Thay đổi Due Soon Within để kiểm tra thông báo cần tính lại.
3. Mở `/app/mts-inventory-planning`. Chọn cùng Forecast Version và **Reuse Existing Forecast / Drop Past Targets** khi origin sớm hơn Planning Date. Tại snapshot 2026-11-27, với tồn và safety stock bằng 0, New Qty là 198 (9W) và 171 (12W). Expected Receipt là 2026-12-04.
4. Để UAT tạo chứng từ, dùng site cô lập hoặc chọn rõ các dòng mua thực sự muốn phát hành. Dùng tài khoản Planner để lưu run, Manager để duyệt và Planner để tạo draft. So sánh ngày cần hàng, warehouse, UOM, số lượng và link của draft với recommendation đã chọn.
