---
name: project-spec
description: Đặc tả hiện trạng hệ thống từ workspace vận hành khi onboarding và cập nhật theo diff khi check-in commit.
---

# Đặc tả hiện trạng hệ thống AGIS

Dùng [SPEC.template.md](SPEC.template.md) cho `management/<project>/SPEC.md`. Sáu phần mô tả hệ thống đang triển khai tại revision đã khảo sát. Giữ ID ổn định để tra cứu qua các lần cập nhật.

## Onboarding

1. Xác định workspace, revision và thay đổi local ảnh hưởng đến hành vi. Kiểm kê điểm vào từ manifest, registry, job và playbook. Dùng [Feature Map](../../pstack/skills/create-verification-skill/references/feature-map-example/README.md) để lập danh mục năng lực theo góc nhìn người dùng và người vận hành. Gộp alias khi chia sẻ cùng hành vi. Ghi rõ nhánh khác biệt hoặc mã đã ngừng dùng.
2. Trước khi viết, lập bảng đối chiếu tạm cho từng ID trong phạm vi. Ghi điểm vào → handler → callee theo import hoặc dispatch thực → nơi đọc/ghi hoặc trả kết quả. Đối với nhánh có điều kiện, ghi mặc định tại điểm vào, điều kiện chọn, fallback, source/status trả về và tác động. Đối chiếu từng alias trước khi gộp. Tên route, docstring và mô tả interface chỉ giúp tìm handler. Mở thân hàm để nhận ra stub, giá trị trả về sớm và callee thực tế. Dùng [architect](../../pstack/skills/architect/SKILL.md) để dựng sơ đồ và cây trách nhiệm từ các đường đã đối chiếu.
3. Đọc routing trong `AGENTS.md` và danh mục skill/playbook native đang được gọi. Theo từng trigger đến tài sản thực thi và thêm năng lực có đầu ra riêng vào Feature Map. Ghi rõ bước xác nhận của agent và bước thực thi của tool ở chỗ có tác động ra ngoài. Chuyển bảng đối chiếu thành mô tả AS-IS và dẫn symbol tại nơi quyết định hành vi. Giữ bảng tạm trong phạm vi công việc.
4. Ghi các kết quả đã quan sát có ảnh hưởng đến độ tin cậy của SPEC ở phần vận hành. Nêu riêng nguồn đối chiếu, môi trường và phạm vi đã xác nhận. Với nhánh chỉ đọc source, đánh dấu phần chưa chạy khi có ý nghĩa vận hành. Dẫn tài sản kiểm thử của sản phẩm cho kịch bản và lệnh chạy chi tiết.

## Check-in commit

Xác định base/head và diff local theo workflow AGIS. Lần theo caller và tài sản dữ liệu bị ảnh hưởng. Cập nhật mục kiến trúc, chức năng, tích hợp hoặc vận hành khi hiện trạng thay đổi. Kiểm lại link và symbol sau khi di chuyển source. Giữ ID của hành vi vẫn tồn tại.

## Nghiệm thu

| Kiểm tra | Điều kiện chấp nhận |
| --- | --- |
| Hành vi và module thực thi | Từ từng mệnh đề quan trọng, mở symbol đã dẫn và lần ngược đến điểm vào qua import hoặc dispatch. Đối chiếu return và lệnh ghi/gửi. Một link tồn tại chưa đủ để xác nhận module thực sự được gọi. |
| Nhánh và tác động | So mặc định theo từng điểm vào, rồi so cả nhánh được chọn và nhánh bị bỏ qua. Với nhánh rủi ro mà có thể tái hiện offline, kiểm phản hồi, số lần gọi callee hoặc trạng thái dữ liệu trên fixture. Nếu chỉ đọc source, ghi đúng phạm vi bằng chứng. |
| Độ phủ nghiệp vụ | Đối chiếu hai lượt riêng giữa Feature Map với registry/route/CLI và với routing skill/playbook. Xác nhận luồng nào đọc, soạn, ghi hoặc gửi và luồng nào cần người dùng duyệt. |
| Cấu trúc tài liệu | Từ gốc AGIS, chạy `python -B engineering/custom/project-spec/check_spec_structure.py`. CI dùng cùng lệnh. Mỗi năng lực có một heading ID và đủ bốn trường theo mẫu. Bảng Feature Map có thể dùng làm mục lục hoặc liệt kê biến thể trong một năng lực. |
| Bàn giao SPEC | Khi onboarding hoặc check-in commit, lưu SPEC ở `management/<project>/` và kiểm cấu trúc. Với repo nguồn public, chia sẻ phần đặc tả có thể đối chiếu từ nguồn công khai theo [ranh giới Git](../../../README.md#phạm-vi-git-của-agis). Với repo private, internal hoặc chưa xác minh, giữ SPEC local. |

Kiểm sơ đồ, cây source và link sau đối chiếu. Đưa phần chưa xác nhận vào mục giới hạn. Giữ credential và dữ liệu riêng tại workspace sản phẩm.
