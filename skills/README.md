# Quy trình tầng tổng

Đọc quy trình khi yêu cầu phù hợp. Không nạp tất cả nội dung vào mỗi phiên.

| Yêu cầu | Quy trình |
| --- | --- |
| Tiếp nhận việc mới, làm rõ đầu ra, chuẩn bị giao việc | [Tiếp nhận và điều phối](intake/SKILL.md) |
| Kiểm tra một kết quả, xem có thể đóng việc chưa | [Đánh giá kết quả](review/SKILL.md) |
| Tiếp tục phiên trước, hỏi tiến độ hoặc việc cần quyết định | [Tổng hợp trạng thái](status/SKILL.md) |

Đây là các quy trình chuyển thể tại workspace, không phải những skill nguyên bản trong hệ thống riêng của Lauren. Các file ở `skills/` là bản chính duy nhất của quy trình và được đọc qua mục lục này. Không cần runtime tự khám phá chúng mới vận hành được. Một điểm vào native, nếu có, chỉ dẫn agent về bootstrap dùng chung; không chứa bản sao logic tiếp nhận, review hoặc trạng thái.
