# Danh mục bot

Hiện chưa có bot chuyên trách nào được tích hợp. Bảng dưới cố ý rỗng. Không có endpoint, lịch chạy hoặc quyền thực thi nào được ngầm cấu hình.

Webex, Zalo, MIS và các chức năng tương tự thuộc tầng bot nhỏ của AGIS. Mỗi bot sở hữu một công việc có giới hạn, báo kết quả về Chief of Staff và dùng chung nguyên tắc điều phối. Những tên này chỉ minh họa phân tầng, chưa phải các mục đã tích hợp. Không tạo một workspace tổng hoặc một hệ thống AI độc lập cho mỗi chức năng.

| Bot | Công việc sở hữu | Hồ sơ | Cách gọi đã xác minh | Trạng thái tích hợp |
| --- | --- | --- | --- | --- |

## Tiếp nhận một bot trong tương lai

Chỉ thực hiện khi người dùng yêu cầu tích hợp bot đó. Không làm bước này trong đợt dựng tầng tổng.

1. Xác định một công việc bot chịu trách nhiệm và những việc bot không nhận. Kiểm tra trùng trách nhiệm với danh mục hiện có.
2. Tạo hồ sơ Markdown trong thư mục này. Ghi tên hoặc ID thật, trách nhiệm, việc không nhận, đầu vào, đầu ra, nguồn dữ liệu, quyền được người dùng cấp và tiêu chí nghiệm thu. Hồ sơ chức năng không phụ thuộc nhà cung cấp AI. Không lưu credential.
3. Ghi nơi nhận kết quả, cách lấy trạng thái, cách hủy và cách xử lý timeout nếu cơ chế gọi có hỗ trợ. Nếu không hỗ trợ thì nói rõ giới hạn đó.
4. Xác định cách thực thi thực tế: công cụ hoặc connector đang có, script/API, hoặc cơ chế agent được người dùng cho phép. Cấu hình riêng của runtime đặt ở vị trí native của runtime đó, tham chiếu hồ sơ chức năng thay vì chép lại nhiệm vụ. Không suy ra khả năng gọi từ một file mô tả.
5. Khi được phép tích hợp, chạy một yêu cầu nhỏ. Kiểm tra đầu ra, danh tính bot và bằng chứng nhận việc. Ghi runtime/phiên bản, cách gọi, ngày kiểm tra và giới hạn. Kết quả chỉ áp dụng cho tổ hợp đã kiểm tra.
6. Thêm hồ sơ vào bảng. Nếu kết nối chưa xác minh, ghi chưa sẵn sàng; Chief of Staff không được gửi công việc thật tới bot đó. Chuyển runtime phải xác minh lại cách gọi, không tự kế thừa trạng thái sẵn sàng.

## Nội dung bàn giao

Brief nằm trong công việc được theo dõi, không tạo thêm một cơ sở dữ liệu. Brief cần mục tiêu, đầu ra, phạm vi được phép, đầu vào hoặc đường dẫn nguồn, tiêu chí nghiệm thu và hạn nếu người dùng có đặt hạn.

Bot trả lại kết quả, vị trí artifact, các kiểm tra đã chạy cùng kết quả, phần chưa kiểm tra và vướng mắc. Nếu có thay đổi mã nguồn, kèm revision. Chief of Staff đối chiếu với brief trước khi đóng việc.

Hồ sơ là tài liệu, không tự tạo tiến trình, subagent hoặc kết nối. Skill hướng dẫn cách làm, bot sở hữu một chức năng, runtime cung cấp môi trường thực thi. Ba vai trò này không đồng nghĩa với nhau. Hiện chưa có cấu hình gọi bot thật và không có dispatcher tự xây.
