# <Tên hệ thống>

## Tổng quan sản phẩm

<Người dùng, mục đích, phạm vi và nguồn khảo sát. Ghi revision hoặc dấu nhận dạng nguồn và các thay đổi local ảnh hưởng đến mô tả.>

## Kiến trúc, công nghệ và cấu trúc source code

<Sơ đồ hệ thống có tác nhân, điểm vào, thành phần xử lý, kho dữ liệu và tích hợp. Ghi chiều giao tiếp và ranh giới giữa hệ thống với nguồn ngoài.>

<Cây thư mục rút gọn. Chú thích trách nhiệm ở mỗi thư mục hoặc file chính. Làm rõ nơi giữ trạng thái, thành phần chỉ đọc, thành phần ghi và những công nghệ ảnh hưởng đường chạy.>

## Chức năng và luồng nghiệp vụ

<Feature Map theo các năng lực hiện có. Liệt kê điểm vào và alias dưới ID tương ứng. Mở rộng các nhánh có khác biệt về nghiệp vụ, dữ liệu hoặc tác động bên ngoài.>

### <ID ổn định> — <Tên năng lực>

- **Điểm vào và đầu vào.** <Tác nhân, UI/API/CLI/job, điều kiện cần, tham số và mặc định có ý nghĩa.>
- **Xử lý và quy tắc.** <Thứ tự xử lý, quyết định chuyển nhánh, luật nghiệp vụ, xử lý lỗi hoặc kết quả rỗng.>
- **Đầu ra và tác động.** <Phản hồi quan sát được và thay đổi trạng thái hoặc dữ liệu.>
- **Nguồn.** <File, symbol, schema hoặc playbook mô tả đúng hành vi tại revision khảo sát.>

## Kiến trúc dữ liệu và tích hợp

<Thực thể, định danh, quan hệ, nguồn có thẩm quyền và nơi lưu. Mô tả luồng đọc/ghi, chuẩn hóa, đồng bộ, điều kiện fallback và hành vi khi nguồn ngoài thiếu dữ liệu.>

## Vận hành và bằng chứng xác minh

<Điều kiện vận hành, điểm vào, cấu hình có ảnh hưởng và cách nhận biết nguồn đang dùng. Ghi ngắn bằng chứng đã có, hành vi được xác nhận, loại môi trường và phạm vi. Dẫn tài sản kiểm chứng hiện hữu khi hữu ích.>

## Giới hạn hệ thống

<Giới hạn của triển khai hoặc dữ liệu và hệ quả. Ghi riêng các nhánh mà kết luận còn dựa trên source hoặc chưa đủ bằng chứng vận hành.>
