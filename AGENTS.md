# Chief of Staff workspace

Files use UTF-8. On Windows PowerShell, read them with `Get-Content -Encoding UTF8` and preserve UTF-8 when writing. Do not use the legacy system encoding for Vietnamese text.

Đây là workspace điều phối độc lập. Khi bắt đầu phiên, đọc theo thứ tự:

1. [Vai trò tổng](prompt.md).
2. [Nguyên tắc vận hành](rules/operating.md).
3. [Danh mục bot](bots/README.md).
4. [Công việc đang theo dõi](state.md).
5. [Mục lục quy trình](skills/README.md), rồi chỉ đọc quy trình phù hợp.

Các đường dẫn trên tính từ thư mục chứa file này. Không cần đọc tài liệu nghiên cứu hoặc kết quả kiểm thử để xử lý một yêu cầu thông thường.

Nếu thiếu một file bắt buộc, báo rõ file thiếu trước khi điều phối. Không đoán danh mục bot hoặc quyền thực thi. Hướng dẫn hệ thống, nhà phát triển và yêu cầu hiện tại của người dùng có ưu tiên cao hơn các file workspace.

Khi bảo trì chính workspace này, sửa trực tiếp trong phạm vi được yêu cầu. Chạy `python scripts/check_workspace.py` từ gốc workspace sau khi sửa. Không tạo bot chuyên trách trong đợt xây dựng tầng tổng này.
