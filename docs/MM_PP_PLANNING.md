# Demand & Material Planning và MTS Inventory Planning

LED Planning dùng **LED Forecast Version** đã duyệt làm nguồn nhu cầu chung. **Demand & Material Planning** xác định vật tư cần chuẩn bị cho phạm vi dự báo. **MTS Inventory Planning** xác định lượng thành phẩm cần bổ sung trong kỳ. Hai luồng lưu kết quả vào **LED MRP Run** và sử dụng chung BOM adapter, ERPNext stock/supply snapshot và MRP engine.

Demand Planner xem trước và lưu Forecast Version nháp. Manufacturing Manager hoặc System Manager có quyền phù hợp phê duyệt qua hành động riêng và xác nhận fallback nếu có. MM và MTS dùng bản Approved.

Trong **Forecast Evaluation**, Demand Planner có thể xem phương pháp được đề xuất cho từng Item, các chỉ số so sánh trên cùng kỳ lịch sử và lý do loại trừ hoặc thiếu dữ liệu. Một Forecast Version dùng một phương pháp do Planner chọn. Khi các Item có đề xuất khác nhau, Planner chọn chung một phương pháp thủ công hoặc đánh giá lại một Item riêng. Evaluation dùng làm bằng chứng phải khớp toàn bộ Item, cấu hình và độ trễ/số ngày dự báo. Khi không có bằng chứng phù hợp, Planner vẫn có thể chọn thủ công.

Trong **Generate Forecast**, chọn **From Date** và **To Date** sau ngày nghiệp vụ, giới hạn ngày kết thúc trong 366 ngày tính từ mốc lịch sử đã xác minh. Số ngày và tổng ở bản xem trước tính theo khoảng yêu cầu, gồm cả hai đầu mút. Forecast Version lưu đủ các ngày từ sau mốc lịch sử tới To Date để các luồng MM/MTS tiếp tục dùng vùng dữ liệu đầy đủ theo quy tắc riêng. Các yêu cầu theo tháng hợp lệ vẫn cho cùng kết quả. Yêu cầu tạo Forecast với ngày đã qua được từ chối, dùng Forecast Evaluation cho việc đánh giá quá khứ.

## Kiểm soát phát hành Feature 003

Phần này mô tả hành vi trong source Feature 003, không phải xác nhận triển khai hoặc nghiệm thu trên site. **Operational release mặc định bị tắt.** Tính toán và lưu MM/MTS vẫn phục vụ phân tích what-if; một run Calculated hay recommendation Approved riêng lẻ không cấp quyền tạo chứng từ mới. Profile phát hành phải khớp site, source, manifest và schema đã được chứng minh, kèm tham chiếu bằng chứng. Bật một cờ cấu hình hoặc gửi proof từ client không đủ điều kiện phát hành. Khi profile chưa được chứng minh, form giữ thông báo unavailable và activation, operational review, tạo draft mới bị chặn.

`LED Operational Release` là bản ghi do service quản lý, có một active run/revision cho mỗi Company. Reviewer có Write Run và quyền nguồn phù hợp dùng **Activate Operational Release** trên MRP Run trước khi duyệt phát hành. Backend kiểm tra lại toàn bộ phạm vi, ngày hoạch định hiện tại và trạng thái nguồn. Review gắn với revision, quyết định hiện tại và định danh nghĩa vụ gồm Company, Item, action, Warehouse, ngày và demand; số thứ tự recommendation không tự xác lập danh tính nghĩa vụ. Với MM, review gắn Purchase Warehouse đã lưu. Với MTS, review hiện gắn đúng `fg_warehouse` trong snapshot và form hiển thị kho nhận áp dụng cho review; chọn kho khác khi tạo request không tái sử dụng được approval đó.

Chỉ Forecast Material Planning và MTS có ngữ cảnh được hỗ trợ mới đi qua kiểm soát này. Generic ERPNext, Snapshot và Linked Plan không có đường tạo draft dự phòng. Source hỗ trợ các batch tiếp theo trong cùng revision, mỗi lần 1–50 recommendation khác nhau, chỉ khi các đầu ra đã phát hành vẫn là Draft nguyên trạng của đúng revision. Backend kiểm tra lại MR, đúng dòng con, Claim, lượng Stock UOM và review trước khi loại riêng các đầu ra đã xác minh đó khỏi phép so sánh nguồn. Không sửa chứng từ hay bỏ qua thay đổi nguồn khác. Batch có thể gồm link hiện có đã chứng minh và dòng mới; retry không phát hành lại phần đã có. Phần tích hợp native của cơ chế này còn cần đối chiếu với bằng chứng kiểm thử thực tế trước nghiệm thu.

MR đã submit, thay đổi lifecycle hoặc allocation không được coi là Draft nguyên trạng để chuẩn hóa. Phát hành delta từ nguồn đã submit hiện bị chặn cho đến khi có chứng minh bảo toàn allocation tương ứng. Tính lại để phân tích vẫn được phép khi nghĩa vụ cũ còn mở. Chuyển sang revision kế tiếp yêu cầu toàn bộ nghĩa vụ đã phát hành được đối chiếu và tất toán: không còn phần MR chưa chuyển đổi, PO chưa nhận hoặc nghĩa vụ sản xuất chưa chứng minh hoàn thành. Không tự chuyển tiếp nghĩa vụ chưa tất toán sang run mới.

Draft Purchase và Manufacture mới dùng Stock UOM của Item, conversion factor bằng 1 và `qty = stock_qty` đúng lượng đã duyệt. Backend kiểm tra precision thực tế của dòng native trước và sau validation. Lượng không biểu diễn được, alternate UOM, amendment hoặc liên kết parent/child không chính xác cần **Needs Review**. Không làm tròn lại quyết định hay sửa chứng từ cũ để cho phép retry. Retry chỉ trả link draft hiện có khi user đọc được và Company, nghĩa vụ, số lượng cùng đúng dòng native đã được chứng minh; không tự tạo chứng từ thay thế.

Nguồn thay đổi yêu cầu tính lại và duyệt lại. Thiếu quyền nguồn/đích, profile không phù hợp, schema không hỗ trợ, vượt giới hạn nguồn hoặc xung đột khóa khiến thao tác bị từ chối; batch không trả thành công từng phần. Claim và release authority theo dõi coverage và quyết định, không giữ chỗ tồn vật lý. Draft không phải MR đã submit, PO đã đặt hay hàng đã nhập. ERPNext tiếp tục sở hữu submit, mua hàng, sản xuất và ghi sổ kho.

## Sử dụng Demand & Material Planning

1. Mở Workspace **LED Planning**, nhóm **Materials Management**, trang **Demand & Material Planning**. Route kỹ thuật vẫn là `demand-forecast-explorer`.
2. Chọn Company, Approved Forecast Version, Finished Goods và From/To Date. Bỏ trống Finished Goods để dùng các mã trong forecast. Chọn Daily, Weekly hoặc Monthly rồi **Apply Filters** để cập nhật biểu đồ, Peak Period, bảng và CSV. Tổng nhu cầu và đơn vị được thể hiện riêng theo từng sản phẩm.
3. Chọn **Plan Materials**. Tab Material Planning giữ các bộ lọc chung. Planning Date dùng ngày hiện tại của site. Chọn các kho hoạch định đang hoạt động và một Purchase Warehouse thuộc nhóm kho đó. Purchase Warehouse là kho nhận hàng cho các draft được tạo từ plan.
4. Chọn **Calculate Material Plan**, xem số mã vật tư, số dòng cần hành động và **Purchase Release Schedule**. Bảng hiển thị Gross Requirement, Allocated Supply, Net Requirement, UOM, Required Date, Release Date và trạng thái từng dòng. **Details** mở nguồn cung, phần request coverage, thành phẩm gốc và các dòng pegging. **Export CSV** xuất các dòng hiện được lọc với số lượng gốc.
5. Dùng **Save Material Plan** để lưu một LED MRP Run. Khi operational profile đã được chứng minh và cho phép sử dụng, người duyệt activate run cho Company rồi chọn các dòng Purchase và ghi quyết định ở **Review Purchase Recommendations** hoặc **Approve Selected** trên form MRP Run. Người có quyền tạo Material Request chọn các dòng Approved của đúng revision và nhấn **Create Purchase Request**. Mỗi recommendation tạo một draft Purchase với đúng ngày cần hàng. Các draft đã liên kết mở từ MRP Run. Claim giữ liên kết giữa recommendation, draft và run. Run giữ liên kết với Forecast Version.

Preview chỉ tính toán. Khi lưu, máy chủ kiểm tra digest của snapshot để phát hiện thay đổi. Manufacturing recommendations trong run Forecast Material Planning phục vụ phân rã và truy vết BOM. Backend giới hạn review và phát hành của loại run này ở Purchase. ERPNext xử lý việc submit, đặt hàng và nhận hàng.

## Đề xuất mua và lịch tiền mua hàng (Feature 005)

*Trạng thái: đã triển khai trong mã nguồn và kiểm thử trên site cô lập, đã nghiệm thu ngày 2026-12-20 cho trình diễn và nghiên cứu. Chưa đủ điều kiện vận hành hằng ngày, chưa đưa lên site đang dùng.*

Từ một material plan đã lưu, chọn **Plan Suppliers & Payments**, hoặc mở **Procurement & Payments** trên Workspace **LED Planning**. Trang có ba phần. Mỗi người chỉ thấy phần thuộc quyền của mình.

1. **Purchase Requirements.** Planner chọn vật tư, có thể giới hạn khoảng ngày cần hàng, rồi bàn giao cho mua hàng. Hệ thống tính lại MRP trước khi lập đề xuất. Kế hoạch phải được tính trong ngày. Nếu có nhiều Forecast Version đã duyệt cùng bao phủ nhu cầu, Planner phải xác nhận phiên bản dùng cho lần mua này. Hệ thống không tự chọn phiên bản mới nhất.
2. **Supplier Comparison.** Purchasing Officer nhập nhà cung cấp, ngày đặt và có thể chia nhiều đợt giao. Hệ thống tính lượng đặt theo lượng tối thiểu và bội số đóng gói, phần thiếu theo từng ngày, chi phí hàng và gợi ý. Gợi ý là phương án hợp lệ, kịp ngày cần và có chi phí hàng thấp nhất. Production Manager duyệt hoặc từ chối.
3. **Payment Projection.** Tiền mua hàng dự kiến theo tuần, tách riêng: dự kiến đã kiểm tra hôm nay, dự kiến cần kiểm tra lại, dự kiến chỉ tư vấn, đã cam kết, phải trả, đã trả và chưa xác định.

Những điểm cần nhớ:

- Duyệt đề xuất **không** tạo Material Request, Purchase Order, Claim, bản ghi phát hành hay bút toán. Phát hành vẫn theo Feature 003 ở trên.
- Phương án có lượng dư chỉ mang tính tư vấn, vì quy tắc phát hành yêu cầu đúng lượng đã duyệt.
- Trước khi duyệt, hệ thống tính lại nhu cầu và kiểm tra lại giá, hiệu lực và trạng thái nhà cung cấp. Có thay đổi thì không duyệt được. Mỗi lần bàn giao, kiểm tra lại hoặc duyệt có thể mất vài phút. Nếu trình duyệt ngắt kết nối, hãy mở lại đề xuất để xem kết quả; thực hiện lại thao tác không tạo bản ghi thứ hai.
- Khi một Forecast Version mới hơn, trùng kỳ và cùng thành phẩm được duyệt, đề xuất cũ chuyển sang **Changed** và không còn tính vào phần dự kiến. Planner lập material plan mới rồi bàn giao lại; người duyệt chọn rõ đề xuất cũ cần thay thế. Chứng từ ERPNext đã có không bị hủy.
- Trước khi lưu quyết định, hệ thống giữ toàn bộ nguồn hoạch định (tồn kho, đơn bán, chứng từ mua, forecast, giá) trong vài giây, đọc lại dữ liệu mới nhất rồi mới lưu. Nguồn đã đổi thì từ chối và không lưu gì. Trong vài giây đó, người khác lưu chứng từ sẽ phải chờ, ở mọi Company. Thay đổi sau khi duyệt được lần kiểm tra kế tiếp báo lại.
- Nếu gặp thông báo **Other users are saving stock, orders or planning data**, chưa có gì được duyệt. Hãy duyệt lại sau ít phút.
- Khi ngày hoạch định đổi, lượng làm tròn có thể đổi nhẹ và đề xuất cần được kiểm tra lại.
- Mở lịch tiền không tính lại MRP. Trang đọc PO, hóa đơn và phiếu chi tại thời điểm mở. Vượt giới hạn 1.000 PO mở, 5.000 dòng PO hoặc 2.000 hóa đơn thì trang yêu cầu thu hẹp phạm vi, không hiển thị tổng thiếu.
- Lịch tiền là tiền mua hàng dự kiến, không phải số dư ngân hàng.

Quy trình chi tiết: [04_INTEGRATED_PROCUREMENT_PAYMENT_PLANNING.bpmn](../INTEGRATED/04_INTEGRATED_PROCUREMENT_PAYMENT_PLANNING.bpmn).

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
| Purchasing Officer | Xử lý Material Request, PO và các bước mua hàng theo quyền native hiện hành. So sánh nhà cung cấp và gửi duyệt đề xuất mua. Không mở MRP Run. |
| System Manager | Các thao tác quản trị và hoạch định trong phạm vi quyền nguồn. |

Đọc tổng hợp yêu cầu quyền truy cập đầy đủ đến phạm vi đã chọn. Một người dùng có User Permission hạn chế cần chọn quy trình hỗ trợ phù hợp với quyền hiện có. Phạm vi stock/supply là các kho đã chọn, có gộp tồn theo Item. Purchase Warehouse là kho nhận, chưa mô phỏng chi phí hay đường vận chuyển giữa kho.

MRP Run là snapshot và mỗi lần tính chỉ phân bổ trong một run. Các run what-if có thể dùng cùng dữ liệu để phân tích. Operational release chỉ cho phép active run/revision của Company tạo coverage mới theo giới hạn ở trên; không có ledger giữ chỗ tồn kho xuyên run. Giá trị release quá hạn giữ nguyên. Với Required Date đã qua, ERPNext yêu cầu xem lại kế hoạch trước khi tạo request mới.

## Production Scenario lịch sử

Backend từ chối Calculate của mô hình coarse qua cả controller và public API trước khi tính hoặc lưu. Form ghi rõ **Historical overlay only**, không dùng shortage/lateness lịch sử làm KPI vận hành và không cung cấp hành động tính coarse mới. Các chuỗi `baseline_json`, `input_json`, `result_json` đã lưu được giữ nguyên, kể cả khoảng trắng và precision; lưu lại không được sửa hoặc chuẩn hóa các chuỗi này. So sánh capacity hiện có trong Production Control giữ quyền và giới hạn hiện hành, không trở thành một scheduling engine mới.

## UAT lịch sử — không phải bằng chứng nghiệm thu Feature 003

1. Mở `http://lmd.localhost:18013/app/demand-forecast-explorer`. Chọn `LED-FC-00005`, `LED-DOWNLIGHT-9W`, 2027-01-01 đến 2027-01-31. So sánh Daily, Weekly, Monthly và CSV. Tổng trước làm tròn là `432.5384414716277241875` Nos.
2. Chọn **Plan Materials** rồi **Calculate Material Plan**. Kiểm tra kho, các KPI, bộ lọc ngày và Details của một dòng chip. Thay đổi Due Soon Within để kiểm tra thông báo cần tính lại.
3. Mở `/app/mts-inventory-planning`. Chọn cùng Forecast Version và **Reuse Existing Forecast / Drop Past Targets** khi origin sớm hơn Planning Date. Tại snapshot 2026-11-27, với tồn và safety stock bằng 0, New Qty là 198 (9W) và 171 (12W). Expected Receipt là 2026-12-04.
4. Các bước tạo chứng từ lịch sử dưới đây không cấp quyền thử trên site hiện hành. Kiểm thử Feature 003 tạo chứng từ chỉ thực hiện trên site cô lập đã được chủ sở hữu cho phép và qua guard isolation/profile của test harness. Dùng tài khoản Planner để lưu run, Manager để duyệt và Planner để tạo draft. So sánh ngày cần hàng, warehouse, UOM, số lượng và link của draft với recommendation đã chọn.
