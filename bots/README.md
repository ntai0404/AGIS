# Danh mục bot

Hiện chưa có bot chuyên trách nào được tích hợp. Bảng dưới cố ý rỗng. Không có endpoint, lịch chạy hoặc quyền thực thi nào được ngầm cấu hình.

| Bot | Công việc sở hữu | Hồ sơ | Cách gọi đã xác minh | Trạng thái tích hợp |
| --- | --- | --- | --- | --- |

## Tiếp nhận một bot trong tương lai

Chỉ thực hiện khi người dùng yêu cầu tích hợp bot đó. Không làm bước này trong đợt dựng tầng tổng.

1. Xác định một công việc bot chịu trách nhiệm và những việc bot không nhận. Kiểm tra trùng trách nhiệm với danh mục hiện có.
2. Tạo hồ sơ Markdown trong thư mục này. Ghi tên hoặc ID thật, phạm vi, đầu vào, đầu ra, nguồn dữ liệu, công cụ cần có, quyền được người dùng cấp và cách gọi cụ thể. Không lưu credential.
3. Ghi nơi nhận kết quả, cách lấy trạng thái, cách hủy và cách xử lý timeout nếu cơ chế gọi có hỗ trợ. Nếu không hỗ trợ thì nói rõ giới hạn đó.
4. Chạy một yêu cầu nhỏ trong phạm vi được phép. Kiểm tra đầu ra, danh tính bot và bằng chứng nhận việc. Chỉ đánh dấu sẵn sàng sau khi kiểm tra thành công.
5. Thêm hồ sơ vào bảng. Nếu kết nối chưa xác minh, ghi chưa sẵn sàng; Chief of Staff không được gửi công việc thật tới bot đó.

## Nội dung bàn giao

Brief nằm trong công việc được theo dõi, không tạo thêm một cơ sở dữ liệu. Brief cần mục tiêu, đầu ra, phạm vi được phép, đầu vào hoặc đường dẫn nguồn, tiêu chí nghiệm thu và hạn nếu người dùng có đặt hạn.

Bot trả lại kết quả, vị trí artifact, các kiểm tra đã chạy cùng kết quả, phần chưa kiểm tra và vướng mắc. Nếu có thay đổi mã nguồn, kèm revision. Chief of Staff đối chiếu với brief trước khi đóng việc.

Hồ sơ là tài liệu, không phải một tiến trình hay Codex subagent configuration. Một bot bên ngoài và một subagent chỉ tồn tại trong phiên là hai hình thức khác nhau; phải chọn và kiểm chứng hình thức thật khi tích hợp.
