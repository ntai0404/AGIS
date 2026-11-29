# Vận hành workspace

## Tiếp nhận công việc

1. Mở thư mục gốc của workspace trong Codex và tạo phiên mới.
2. Gửi mục tiêu, đầu ra và các giới hạn đã biết. Không cần nhớ tên skill.
3. Kiểm tra brief và phần còn thiếu trong câu trả lời. Với việc chuyên trách lúc danh mục rỗng, mong đợi brief đã soạn và phần thực thi `BLOCKED`, chưa gửi đi.
4. Với công việc kéo dài, kiểm tra mục tương ứng trong [state.md](../state.md). Không tạo thêm một bảng theo dõi song song.

Ví dụ:

```text
Chuẩn bị brief để một bot chuyên trách sau này kiểm tra báo cáo tháng.
Đầu ra cần là danh sách sai lệch kèm vị trí bằng chứng.
Chưa giao việc, chưa có báo cáo đầu vào và không tạo bot.
```

## Tiếp tục ở phiên mới

Mở cùng thư mục và yêu cầu tóm tắt công việc còn mở. Agent đọc state.md, phân biệt trạng thái đã lưu với dữ kiện mới, rồi tiếp tục phần được phép. File này chỉ lưu dữ liệu đã được ghi; không tự khôi phục lịch sử chat hoặc thông tin nằm trong dịch vụ ngoài.

Nếu chỉ xem trạng thái, yêu cầu không thay đổi file. Nếu đổi phạm vi, nói rõ công việc nào thay đổi. Không chạy hai phiên cùng cập nhật state.md.

## Kiểm tra một kết quả

Cung cấp brief, artifact và bằng chứng có sẵn. Agent phải đánh giá theo từng tiêu chí. Kết quả chưa chạy là `NOT_TESTED`; đầu ra được báo hoàn thành nhưng chưa truy cập được không đủ để đóng việc.

Nếu artifact nằm ngoài workspace, quyền đọc phụ thuộc phiên Codex. Không di chuyển dữ liệu nhạy cảm vào workspace chỉ để vượt qua giới hạn quyền.

## Tiếp nhận bot sau này

Làm theo [hướng dẫn tiếp nhận](../bots/README.md) khi có yêu cầu tích hợp cụ thể. Chọn cách gọi dựa trên khả năng thực tế của bot và công cụ Codex lúc đó. Hồ sơ Markdown không tự cấp quyền và không tự tạo kết nối.

## Bảo trì

Sửa vai trò tại prompt.md, nguyên tắc tại rules/operating.md, quy trình tại đúng SKILL.md. Không nhân bản cùng nội dung sang adapter. Sau khi sửa, chạy:

```powershell
python scripts/check_workspace.py --empty-roster
```

Sau khi có bot thật trong tương lai, bỏ `--empty-roster`. Chạy lại các [kịch bản hành vi](verification.md) bị ảnh hưởng bởi thay đổi. Mở phiên mới nếu chỉ dẫn chưa cập nhật.
