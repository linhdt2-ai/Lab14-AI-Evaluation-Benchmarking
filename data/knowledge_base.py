"""
Knowledge Base - Tài liệu IT Support nội bộ (20 documents)
Mô phỏng Vector DB cho bài lab AI Evaluation.
"""

DOCUMENTS = [
    {
        "id": "doc_001",
        "title": "Hướng dẫn đổi mật khẩu tài khoản",
        "category": "account_management",
        "content": (
            "Quy trình đổi mật khẩu tài khoản công ty: "
            "Đăng nhập vào cổng nội bộ tại portal.company.vn, chọn 'Cài đặt' > 'Bảo mật' > 'Đổi mật khẩu'. "
            "Mật khẩu mới phải có ít nhất 12 ký tự, bao gồm chữ hoa, chữ thường, số và ký tự đặc biệt (@#$%^&*). "
            "Mật khẩu có hiệu lực 90 ngày, sau đó hệ thống sẽ yêu cầu đổi bắt buộc. "
            "Không chia sẻ mật khẩu với bất kỳ ai, kể cả IT Support. "
            "Không dùng lại 5 mật khẩu gần nhất. "
            "Nếu quên mật khẩu, liên hệ helpdesk@company.vn hoặc gọi nội bộ ext.1234."
        ),
        "tags": ["mật khẩu", "đổi mật khẩu", "bảo mật", "tài khoản", "portal"],
    },
    {
        "id": "doc_002",
        "title": "Chính sách bảo mật và xác thực đa yếu tố (MFA)",
        "category": "security",
        "content": (
            "Xác thực đa yếu tố (MFA) bắt buộc cho mọi tài khoản từ ngày 01/01/2024. "
            "Sử dụng ứng dụng Google Authenticator hoặc Microsoft Authenticator để lấy mã OTP 6 chữ số, có hiệu lực 30 giây. "
            "Nếu mất thiết bị MFA, liên hệ IT Support ngay lập tức để vô hiệu hóa khẩn cấp. "
            "Sau 5 lần nhập sai mật khẩu, tài khoản bị khóa 30 phút. "
            "Sau 10 lần sai trong ngày, tài khoản bị khóa vĩnh viễn và cần IT mở khóa thủ công. "
            "Đăng nhập từ IP lạ sẽ kích hoạt cảnh báo qua email. "
            "Phiên đăng nhập tự động hết hạn sau 8 giờ không hoạt động."
        ),
        "tags": ["MFA", "xác thực", "bảo mật", "OTP", "khóa tài khoản", "two-factor"],
    },
    {
        "id": "doc_003",
        "title": "Hướng dẫn cài đặt và sử dụng VPN",
        "category": "network",
        "content": (
            "VPN cho phép nhân viên kết nối an toàn vào mạng nội bộ khi làm việc từ xa. "
            "Tải VPN Client từ portal.company.vn/downloads (chỉ dùng bản chính thức). "
            "Server Address: vpn.company.vn. Đăng nhập bằng tài khoản công ty và xác thực MFA. "
            "Bắt buộc bật VPN khi truy cập: file server nội bộ, hệ thống ERP, Jira, Confluence. "
            "Không bắt buộc cho: email Google Workspace, Slack, Zoom. "
            "Khắc phục sự cố: Kết nối chậm → đổi sang server VPN-SG hoặc VPN-JP. "
            "Không kết nối được → kiểm tra internet, khởi động lại ứng dụng VPN. "
            "Lỗi OTP → đảm bảo thời gian hệ thống chính xác (OTP phụ thuộc vào thời gian)."
        ),
        "tags": ["VPN", "mạng", "làm việc từ xa", "kết nối", "vpn.company.vn"],
    },
    {
        "id": "doc_004",
        "title": "Hướng dẫn sử dụng email công ty (Google Workspace)",
        "category": "email",
        "content": (
            "Email công ty sử dụng Google Workspace với định dạng: ten.ho@company.vn. "
            "Dung lượng lưu trữ email: 30 GB mỗi tài khoản. "
            "Kích thước file đính kèm tối đa: 25 MB trực tiếp, dùng Google Drive link cho file lớn hơn. "
            "Quy tắc đặt tên: Subject email phải có [URGENT], [ACTION NEEDED], hoặc [FYI] ở đầu. "
            "Không gửi thông tin mật, mật khẩu, hoặc dữ liệu khách hàng qua email. "
            "Email lưu trữ tự động sau 2 năm. "
            "Cấu hình email trên điện thoại: IMAP/SMTP qua Google, cần bật 'Less Secure Apps' hoặc dùng App Password."
        ),
        "tags": ["email", "Google Workspace", "gmail", "thư điện tử", "IMAP"],
    },
    {
        "id": "doc_005",
        "title": "Quy định sử dụng thiết bị cá nhân (BYOD Policy)",
        "category": "policy",
        "content": (
            "Chính sách BYOD (Bring Your Own Device) cho phép nhân viên dùng thiết bị cá nhân để làm việc với điều kiện: "
            "Cài đặt phần mềm MDM (Mobile Device Management) do IT cung cấp. "
            "Thiết bị phải chạy iOS 15+ hoặc Android 10+. "
            "Bắt buộc có mã PIN/mật khẩu màn hình khóa tối thiểu 6 chữ số. "
            "IT có quyền xóa từ xa dữ liệu công ty trên thiết bị nếu thiết bị bị mất hoặc nhân viên nghỉ việc. "
            "Không rooted/jailbroken device được phép truy cập hệ thống công ty. "
            "Thiết bị cá nhân không được truy cập hệ thống tài chính (ERP, kế toán)."
        ),
        "tags": ["BYOD", "thiết bị cá nhân", "điện thoại", "MDM", "chính sách"],
    },
    {
        "id": "doc_006",
        "title": "Chính sách làm việc từ xa (Remote Work Policy)",
        "category": "policy",
        "content": (
            "Nhân viên được phép làm việc từ xa tối đa 3 ngày/tuần, phải thông báo trước cho quản lý ít nhất 1 ngày. "
            "Bắt buộc: có kết nối internet ổn định (tối thiểu 10 Mbps), không gian làm việc yên tĩnh cho họp video. "
            "Bắt buộc bật VPN khi truy cập tài nguyên nội bộ. "
            "Giờ làm việc core hours: 9:00 - 17:00, phải có mặt (online) và phản hồi trong 15 phút. "
            "Không làm việc từ quán cà phê công cộng hoặc nơi có wifi không bảo mật khi xử lý dữ liệu nhạy cảm. "
            "Yêu cầu bật camera trong các cuộc họp team quan trọng (All-hands, Sprint Review, 1-on-1)."
        ),
        "tags": ["remote work", "làm việc từ xa", "WFH", "hybrid", "chính sách"],
    },
    {
        "id": "doc_007",
        "title": "Hướng dẫn backup và phục hồi dữ liệu",
        "category": "data_management",
        "content": (
            "Dữ liệu quan trọng phải được backup theo quy tắc 3-2-1: 3 bản sao, 2 loại media khác nhau, 1 bản offsite. "
            "File server công ty tự động backup mỗi ngày lúc 2:00 AM, lưu 30 ngày. "
            "Nhân viên tự backup dữ liệu local bằng Google Drive Sync (được cấp 100 GB). "
            "Phục hồi file từ backup: liên hệ IT Support với thông tin: tên file, thư mục, ngày cuối cùng chỉnh sửa. "
            "Thời gian xử lý yêu cầu phục hồi: 4 giờ làm việc cho dữ liệu thông thường, 1 giờ cho dữ liệu khẩn cấp. "
            "Không lưu dữ liệu công ty trên USB cá nhân hoặc dịch vụ cloud cá nhân (Dropbox, iCloud cá nhân)."
        ),
        "tags": ["backup", "phục hồi dữ liệu", "Google Drive", "file server", "3-2-1"],
    },
    {
        "id": "doc_008",
        "title": "Quy trình yêu cầu mua phần cứng mới",
        "category": "hardware",
        "content": (
            "Quy trình yêu cầu phần cứng mới: Điền form yêu cầu trên Jira Service Desk > 'Hardware Request'. "
            "Thông tin cần điền: loại thiết bị, cấu hình yêu cầu, lý do nghiệp vụ, ngân sách ước tính. "
            "Phê duyệt: Manager phê duyệt cho items < 5 triệu VND, Director phê duyệt cho 5-20 triệu, CFO cho > 20 triệu. "
            "Thời gian xử lý: 5-7 ngày làm việc sau khi được phê duyệt. "
            "Laptop tiêu chuẩn cấp cho nhân viên mới: MacBook Air M2 hoặc Dell XPS 13 (tùy bộ phận). "
            "Thiết bị ngoại vi (chuột, bàn phím, tai nghe) được cấp theo nhu cầu có xác nhận từ manager. "
            "Thiết bị hỏng trong bảo hành: báo IT trong 24 giờ để được hỗ trợ bảo hành."
        ),
        "tags": ["phần cứng", "laptop", "mua sắm", "Jira", "thiết bị", "hardware request"],
    },
    {
        "id": "doc_009",
        "title": "Hướng dẫn sử dụng hệ thống quản lý ticket (Jira Service Desk)",
        "category": "helpdesk",
        "content": (
            "Hệ thống ticket IT Support tại: helpdesk.company.vn (hoặc qua ứng dụng Jira). "
            "Tạo ticket mới: chọn loại yêu cầu (Incident / Service Request / Change Request). "
            "Mức độ ưu tiên: Critical (ảnh hưởng toàn công ty) → 1h SLA, High (ảnh hưởng nhóm) → 4h SLA, "
            "Medium (1 người, chặn công việc) → 8h SLA, Low (không chặn công việc) → 2 ngày SLA. "
            "Theo dõi tiến độ ticket qua email tự động hoặc đăng nhập vào helpdesk.company.vn. "
            "Escalate ticket: Nếu quá SLA, nhấn 'Escalate' hoặc email manager của IT. "
            "Hotline hỗ trợ khẩn cấp 24/7 (chỉ cho Critical): +84-28-1234-5678."
        ),
        "tags": ["Jira", "ticket", "helpdesk", "IT support", "SLA", "incident"],
    },
    {
        "id": "doc_010",
        "title": "Hướng dẫn cài đặt phần mềm được phép",
        "category": "software",
        "content": (
            "Danh sách phần mềm được phép cài đặt tự do (Whitelist): "
            "Google Chrome, Mozilla Firefox, VS Code, IntelliJ IDEA, Postman, Git, Docker Desktop, Slack, Zoom, Notion. "
            "Phần mềm cần phê duyệt IT trước khi cài: bất kỳ phần mềm không có trong danh sách trên. "
            "Nghiêm cấm cài đặt: phần mềm crack/pirated, torrent client, remote desktop lạ (AnyDesk cá nhân), "
            "cryptocurrency mining software. "
            "Cài đặt phần mềm không phê duyệt có thể dẫn đến cảnh cáo, vi phạm lần 2 bị thu hồi quyền admin local. "
            "Yêu cầu cài phần mềm mới: tạo ticket Jira loại 'Software Request' với use case rõ ràng."
        ),
        "tags": ["phần mềm", "cài đặt", "whitelist", "software", "VS Code", "Docker"],
    },
    {
        "id": "doc_011",
        "title": "Quy trình báo cáo sự cố bảo mật",
        "category": "security",
        "content": (
            "Báo cáo ngay lập tức (trong 1 giờ) nếu phát hiện: email phishing, malware, rò rỉ dữ liệu, "
            "truy cập trái phép, thiết bị bị mất/đánh cắp. "
            "Cách báo cáo: Email security@company.vn + CC manager của bạn. "
            "Subject: [SECURITY INCIDENT] - [mô tả ngắn gọn]. "
            "Thông tin cần cung cấp: thời gian phát hiện, mô tả sự cố, thiết bị/tài khoản bị ảnh hưởng, "
            "các hành động đã thực hiện. "
            "KHÔNG tự ý xử lý malware, KHÔNG tắt thiết bị trừ khi Security Team yêu cầu. "
            "Hotline Security khẩn cấp: ext.9999. "
            "Phishing email: Forward toàn bộ (với headers) đến phishing@company.vn rồi xóa."
        ),
        "tags": ["bảo mật", "security incident", "phishing", "malware", "báo cáo sự cố"],
    },
    {
        "id": "doc_012",
        "title": "Hướng dẫn đặt lịch họp và sử dụng phòng họp",
        "category": "collaboration",
        "content": (
            "Đặt phòng họp qua Google Calendar: tạo event, thêm phòng họp từ mục 'Add rooms'. "
            "Phòng họp tại HCM Office: Phòng Mekong (10 người), Phòng Saigon (6 người), Phòng Bến Nghé (4 người). "
            "Phòng họp online: sử dụng Google Meet (tự động tạo link khi tạo event trên Google Calendar). "
            "Quy tắc sử dụng phòng họp: cancel đặt phòng nếu không dùng (trước 30 phút), "
            "dọn dẹp sau khi dùng, không ăn uống trong phòng họp có màn hình lớn. "
            "Thiết bị hội nghị: TV 75 inch + camera Logitech (mỗi phòng), wireless presenter Logitech Spotlight. "
            "Hỗ trợ AV: liên hệ IT qua ext.1235 hoặc tạo ticket Jira loại 'AV Support'."
        ),
        "tags": ["phòng họp", "Google Calendar", "Google Meet", "đặt phòng", "họp trực tuyến"],
    },
    {
        "id": "doc_013",
        "title": "Chính sách lưu trữ tài liệu trên Google Drive",
        "category": "data_management",
        "content": (
            "Cấu trúc thư mục chuẩn trên Google Drive công ty (Shared Drive): "
            "1. Company-wide: Policies, Templates, Company Handbook. "
            "2. Department folders: chỉ department members có quyền truy cập. "
            "3. Project folders: tạo theo format [YEAR]-[PROJECT_CODE]-[PROJECT_NAME]. "
            "Phân quyền: Editor (chỉnh sửa), Commenter (bình luận), Viewer (chỉ xem). "
            "Không share link 'Anyone with the link' cho tài liệu nội bộ. "
            "Tài liệu nhạy cảm (HR, tài chính, hợp đồng): phải đặt 'Restricted' và chỉ share từng cá nhân. "
            "Dung lượng Shared Drive: không giới hạn (Google Workspace Business Plus). "
            "Tài liệu không hoạt động sau 3 năm được chuyển sang archive tự động."
        ),
        "tags": ["Google Drive", "lưu trữ", "tài liệu", "phân quyền", "Shared Drive"],
    },
    {
        "id": "doc_014",
        "title": "Khắc phục sự cố màn hình xanh (BSOD) trên Windows",
        "category": "troubleshooting",
        "content": (
            "Màn hình xanh (Blue Screen of Death - BSOD) thường do driver lỗi, RAM hỏng, hoặc phần mềm xung đột. "
            "Bước 1: Ghi lại mã lỗi hiển thị (ví dụ: IRQL_NOT_LESS_OR_EQUAL, PAGE_FAULT_IN_NONPAGED_AREA). "
            "Bước 2: Khởi động lại máy và xem có xảy ra lại không. "
            "Bước 3: Chạy Windows Memory Diagnostic (tìm kiếm 'Memory Diagnostic' trong Start Menu). "
            "Bước 4: Cập nhật driver đồ họa và chipset từ website nhà sản xuất. "
            "Bước 5: Chạy 'sfc /scannow' trong Command Prompt với quyền Admin để kiểm tra file hệ thống. "
            "Nếu BSOD xảy ra liên tục (> 3 lần/ngày): tạo ticket IT với mã lỗi, thời gian xảy ra, và ảnh chụp màn hình."
        ),
        "tags": ["BSOD", "màn hình xanh", "Windows", "lỗi hệ thống", "troubleshooting", "driver"],
    },
    {
        "id": "doc_015",
        "title": "Quy trình onboarding nhân viên mới (IT Setup)",
        "category": "onboarding",
        "content": (
            "Quy trình IT cho nhân viên mới (hoàn thành trong ngày đầu tiên): "
            "1. Nhận thiết bị từ IT (laptop, chuột, bàn phím, tai nghe). "
            "2. Đặt mật khẩu lần đầu tại portal.company.vn/first-login (link gửi qua email cá nhân). "
            "3. Cài đặt MFA (Google Authenticator) theo hướng dẫn trong email chào mừng. "
            "4. Tải và cài đặt các phần mềm bắt buộc: Slack, Zoom, VPN Client, Google Drive Desktop. "
            "5. Join các Slack channels: #general, #it-support, #[department]. "
            "6. Hoàn thành training bảo mật online tại training.company.vn (bắt buộc trong tuần đầu). "
            "IT Buddy: nhân viên IT được phân công hỗ trợ trong 2 tuần đầu, liên hệ qua Slack."
        ),
        "tags": ["onboarding", "nhân viên mới", "setup", "first login", "IT buddy"],
    },
    {
        "id": "doc_016",
        "title": "Hướng dẫn cấu hình máy in và máy scan",
        "category": "hardware",
        "content": (
            "Máy in văn phòng HCM: HP LaserJet Enterprise M608 (Tầng 3), Canon imageRUNNER ADVANCE C5560i (Tầng 5). "
            "Kết nối máy in: Windows → Settings > Printers > Add Printer > chọn 'printer.company.local'. "
            "Mac → System Preferences > Printers & Scanners > + > tìm 'HP LaserJet' hoặc 'Canon iR'. "
            "In màu: mặc định in đen trắng để tiết kiệm, cần approval manager để in màu số lượng lớn (> 50 trang). "
            "Scan tài liệu: dùng nút Scan trên máy in, chọn 'Scan to Email' hoặc 'Scan to Google Drive'. "
            "Máy in không nhận lệnh in: restart print spooler (Windows: services.msc > Print Spooler > Restart). "
            "Kẹt giấy: mở cửa phía trước/sau theo hướng dẫn trên nhãn máy, rút giấy nhẹ nhàng."
        ),
        "tags": ["máy in", "máy scan", "printer", "HP", "Canon", "in ấn"],
    },
    {
        "id": "doc_017",
        "title": "Hướng dẫn bảo mật khi làm việc nơi công cộng",
        "category": "security",
        "content": (
            "Khi làm việc ở quán cà phê, sân bay, hoặc nơi công cộng: "
            "1. Luôn bật VPN trước khi kết nối WiFi công cộng. "
            "2. Dùng màn hình chắn riêng tư (privacy screen filter) để ngăn nhìn trộm. "
            "3. Không để laptop không người trông coi. Khóa màn hình khi rời bàn (Win+L / Cmd+Ctrl+Q). "
            "4. Không xử lý tài liệu nhạy cảm (HR, tài chính, hợp đồng) ở nơi đông người. "
            "5. Không cắm USB lạ vào laptop công ty. "
            "6. Nếu cần in tài liệu mật: chỉ dùng máy in công ty, không dùng dịch vụ in ngoài. "
            "7. Tắt Bluetooth và WiFi khi không dùng để tránh tấn công Man-in-the-Middle. "
            "Phí hỗ trợ làm việc ngoài văn phòng: 500.000 VND/tháng (nộp hóa đơn cho HR)."
        ),
        "tags": ["bảo mật", "nơi công cộng", "WiFi", "VPN", "privacy screen", "laptop"],
    },
    {
        "id": "doc_018",
        "title": "Hướng dẫn sử dụng Slack cho nội bộ",
        "category": "collaboration",
        "content": (
            "Slack là công cụ giao tiếp chính của công ty. Workspace: company.slack.com. "
            "Quy ước channel: #team-[tên nhóm], #proj-[tên dự án], #topic-[chủ đề], #announce-[thông báo]. "
            "Mentions: @here (notify online members), @channel (notify all members), @[tên] (cá nhân). "
            "Dùng thread để trả lời thay vì post mới trong channel để giảm noise. "
            "Giờ im lặng: không expect trả lời sau 19:00 hoặc cuối tuần trừ khẩn cấp. "
            "Lưu trữ file: upload file < 1 GB trực tiếp, file lớn hơn dùng Google Drive link. "
            "Không chia sẻ thông tin nhạy cảm qua Slack DM, dùng Google Drive với phân quyền đúng. "
            "Workflow Automation: dùng Slack Workflow Builder cho các quy trình lặp lại (approval, standup)."
        ),
        "tags": ["Slack", "giao tiếp", "channel", "workspace", "nội bộ"],
    },
    {
        "id": "doc_019",
        "title": "Quy trình xử lý sự cố mạng văn phòng",
        "category": "network",
        "content": (
            "Sự cố mạng văn phòng: Kiểm tra đèn LED router/switch (xanh = OK, đỏ/tắt = lỗi). "
            "Bước 1: Thử kết nối thiết bị khác vào cùng điểm mạng - nếu cùng lỗi: lỗi hạ tầng. "
            "Bước 2: Restart modem/router cục bộ (tắt 30 giây, bật lại). "
            "Bước 3: Kiểm tra cổng Ethernet bằng cáp khác nếu dùng có dây. "
            "WiFi yếu: di chuyển gần Access Point, tránh vật cản kim loại, dùng băng tần 5GHz (nhanh hơn). "
            "SSIDs công ty: Company-5G (5GHz, ưu tiên dùng), Company-2.4G (2.4GHz, dự phòng), Company-Guest (chỉ cho khách). "
            "Sự cố toàn văn phòng: báo ngay IT qua Slack #it-emergency hoặc ext.1234. "
            "SLA khôi phục mạng: 30 phút cho văn phòng chính, 2 giờ cho chi nhánh."
        ),
        "tags": ["mạng", "WiFi", "internet", "sự cố mạng", "router", "network"],
    },
    {
        "id": "doc_020",
        "title": "Chính sách nghỉ phép và thông báo cho IT",
        "category": "hr_policy",
        "content": (
            "Khi nghỉ phép dài hạn (> 5 ngày) hoặc nghỉ việc, nhân viên cần thông báo IT để: "
            "1. Setup email auto-reply và chuyển tiếp email quan trọng. "
            "2. Chuyển giao quyền sở hữu file/folder Google Drive cho người thay thế. "
            "3. Thu hồi thiết bị công ty (laptop, điện thoại, badge) trong ngày làm việc cuối. "
            "4. Revoke tất cả access: VPN, Slack, Jira, hệ thống nội bộ trong vòng 24 giờ sau khi nghỉ. "
            "Quy trình offboarding IT hoàn chỉnh: 2-3 ngày làm việc, cần thông báo IT trước 1 tuần. "
            "Dữ liệu công ty trên thiết bị cá nhân sẽ bị xóa từ xa (MDM wipe). "
            "License phần mềm (Adobe, JetBrains, etc.) sẽ được thu hồi và tái phân bổ."
        ),
        "tags": ["nghỉ phép", "offboarding", "HR", "thu hồi thiết bị", "access revoke"],
    },
]

# Tạo index theo ID để tra cứu nhanh
DOCUMENT_INDEX = {doc["id"]: doc for doc in DOCUMENTS}


def get_all_documents():
    """Trả về toàn bộ danh sách documents."""
    return DOCUMENTS


def get_document_by_id(doc_id: str):
    """Tra cứu document theo ID."""
    return DOCUMENT_INDEX.get(doc_id)


def get_documents_text() -> list[tuple[str, str]]:
    """Trả về list of (doc_id, full_text) để build TF-IDF index."""
    return [(doc["id"], f"{doc['title']}. {doc['content']}") for doc in DOCUMENTS]
