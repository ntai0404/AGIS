---
name: cos-intake
description: Tiếp nhận và chuẩn bị điều phối một công việc trong workspace Chief of Staff, gồm mục tiêu, phạm vi, chủ sở hữu và tiêu chí nghiệm thu.
---

# Tiếp nhận và điều phối

Đọc [trạng thái](../../state.md) và [danh mục bot](../../bots/README.md). Áp dụng [nguyên tắc vận hành](../../rules/operating.md).

1. Xác định kết quả người dùng muốn và phần việc đã được cho phép. Nếu việc đã tồn tại, cập nhật brief đó. Chỉ hỏi điều chưa rõ làm thay đổi đầu ra hoặc quyền thực hiện.
2. Soạn brief với mục tiêu, đầu ra, phạm vi, nguồn đầu vào và tiêu chí nghiệm thu quan sát được. Không tự bịa deadline hoặc yêu cầu nghiệp vụ.
3. Với việc tầng tổng có thể làm, thực hiện trực tiếp. Với việc chuyên trách, tìm bot phù hợp và kiểm tra cách gọi thật cùng quyền của phiên.
4. Nếu chưa có bot hoặc kết nối, hoàn thành brief, ghi `BLOCKED` cho phần thực thi và nói rõ chưa gửi. Không tạo bot thay thế. Ghi một bước tiếp theo cụ thể.
5. Nếu có bot sẵn sàng và việc đã được phép giao, gửi brief qua cách gọi đã xác minh. Lưu xác nhận nhận việc hoặc run ID nếu có. Chỉ chuyển `IN_PROGRESS` khi có bằng chứng bắt đầu. Không gửi trùng khi kết quả gửi chưa rõ.
6. Nếu cần theo dõi tiếp, cập nhật một mục trong state.md. Khi trả lời, nêu phần đã làm, phần còn chờ và ai cần làm bước kế tiếp.

Việc soạn brief hoàn tất không đồng nghĩa công việc chuyên trách hoàn tất. Có thể báo brief đã xong và phần thực thi vẫn `BLOCKED` trong cùng một câu trả lời.
