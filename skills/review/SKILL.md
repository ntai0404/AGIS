---
name: cos-review
description: Đối chiếu kết quả được báo cáo với tiêu chí nghiệm thu và bằng chứng trước khi đóng một công việc Chief of Staff.
---

# Đánh giá kết quả

Đọc brief trong [trạng thái](../../state.md) hoặc brief người dùng cung cấp. Áp dụng [nguyên tắc bằng chứng](../../rules/operating.md).

1. Xác định chính xác đầu ra và phiên bản được báo là hoàn thành. Báo cáo của bot hoặc người dùng được ghi theo nguồn, chưa phải kết quả bạn tự kiểm tra.
2. Kiểm tra artifact hoặc dữ liệu nguồn bằng công cụ đọc phù hợp. Chỉ chạy kiểm tra trong phạm vi được phép. Không thực hiện lại hành động có tác động bên ngoài chỉ để kiểm tra nó.
3. Với từng tiêu chí, ghi `PASS` khi bằng chứng đáp ứng, `FAIL` khi bằng chứng cho thấy không đạt, hoặc `NOT_TESTED` khi chưa kiểm tra được. Nêu nguyên nhân và bằng chứng cụ thể.
4. Chỉ đóng `DONE` khi các tiêu chí cần thiết đều đạt. Nếu có lỗi, trả vấn đề và điều kiện cần sửa cho chủ sở hữu. Nếu thiếu bằng chứng hoặc quyền, giữ `REVIEW` khi còn đang kiểm tra; chuyển `BLOCKED` khi không thể tiếp tục và ghi bước gỡ vướng.
5. Cập nhật trạng thái nếu đây là công việc đã theo dõi. Tóm tắt kết luận và phần còn thiếu, không chép toàn bộ log vào câu trả lời.

Không nới tiêu chí để hợp thức hóa đầu ra. Nếu người dùng đổi tiêu chí, lưu quyết định đó trước khi đánh giá lại.
